"""
Beta Tester plugin for CTFd.

Grants specific *regular* users early access to challenges (before the CTF
start time, and when challenge visibility is set to "Admins only") so they can
test challenges and report issues — WITHOUT giving them any admin privileges.

Design
------
Beta testers stay ``type="user"``. They are NOT promoted to admin: doing so
would hand them the entire ``/api/v1`` admin surface (every flag, every user,
full config), which only an ``/admin``-path filter cannot contain since admin
power is decided by ``is_admin()`` everywhere, not by URL.

Instead we widen exactly two predicates, and only for beta testers, by
replacing names that the relevant code resolves at call time:

  * ``ctftime()`` — rebound in the source and in every module that imported it
    by name (``utils.decorators`` for ``during_ctf_time_only``,
    ``api.v1.challenges`` for solve/fail recording, ``views`` for challenge file
    downloads). This makes a beta tester a fully "in-time" player.
  * ``is_admin()`` in ``utils.decorators.visibility`` only — used by the
    challenge/score/account visibility gates, so beta testers can see challenges
    even when visibility is set to "Admins only".

``CTFd.utils.user.is_admin`` and ``@admins_only`` are deliberately left
untouched, so beta testers gain zero admin power.

Beta testers otherwise play exactly like normal users: because ``ctftime()`` is
widened for them in every module that gates gameplay, their correct submissions
ARE recorded as solves, so prerequisite-gated challenges unlock and they can
progress through the CTF. Their solves count on the scoreboard during the beta
window — clear the beta test data before the public CTF starts.
"""

from flask import (
    Blueprint,
    has_request_context,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import CTFd.utils.decorators as _decorators
import CTFd.utils.decorators.visibility as _visibility
from CTFd.cache import cache
from CTFd.models import Users, db
from CTFd.utils.decorators import admins_only
from CTFd.utils.user import authed

betatester_blueprint = Blueprint(
    "betatester", __name__, template_folder="templates"
)


# Tracks which users are beta testers. No __tablename__ on purpose: keep the
# Flask-SQLAlchemy default ("beta_testers") so existing installs are unchanged.
class BetaTesters(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"))


@cache.memoize()
def get_betatester_ids():
    """Cached set of beta tester user ids. Invalidated on add/remove."""
    return {row.user_id for row in BetaTesters.query.all()}


def _clear_betatester_cache():
    cache.delete_memoized(get_betatester_ids)


def is_betatester(user_id=None):
    """True if the given user (or the current user) is a beta tester."""
    if user_id is None:
        # ctftime() may be evaluated outside a request (CLI, tasks); stay safe.
        if not has_request_context() or not authed():
            return False
        user_id = session["id"]
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return False
    return user_id in get_betatester_ids()


# ---------------------------------------------------------------------------
# Gate bypass: make beta testers behave like normal *in-time* users.
# ---------------------------------------------------------------------------
_PATCHED = False


def _install_betatester_gate_bypass():
    """Widen exactly two predicates, and only for beta testers:

      * ``ctftime()`` — so they pass ``during_ctf_time_only``, so the challenges
        API records their solves/fails (prerequisite-gated challenges unlock and
        they progress), and so they can download challenge files before start.
      * ``is_admin()`` *inside the visibility module only* — so they can see
        challenges when challenge visibility is set to "Admins only".

    ``CTFd.utils.user.is_admin`` and ``@admins_only`` are never touched, so beta
    testers get no admin power. Normal users are unaffected: each wrapper only
    *adds* a True for beta testers on top of the original result.
    """
    global _PATCHED
    if _PATCHED:
        return

    import CTFd.api.v1.challenges as _challenges
    import CTFd.utils.dates as _dates
    import CTFd.views as _views

    _orig_ctftime = _dates.ctftime
    _orig_visibility_is_admin = _visibility.is_admin

    def ctftime_or_betatester():
        # Live CTF: cheap path, the betatester set is never queried.
        return _orig_ctftime() or is_betatester()

    def is_admin_or_betatester():
        return _orig_visibility_is_admin() or is_betatester()

    # ``from CTFd.utils.dates import ctftime`` copied the reference into each
    # consumer module, so rebind the source and every namespace that uses it.
    # These names are resolved at call time inside the already-applied
    # decorators/views, so swapping the module attribute is enough.
    for module in (_dates, _decorators, _challenges, _views):
        module.ctftime = ctftime_or_betatester
    _visibility.is_admin = is_admin_or_betatester
    _PATCHED = True


# ---------------------------------------------------------------------------
# Admin management UI (real admins only).
# ---------------------------------------------------------------------------
@betatester_blueprint.route("/admin/betatesters", methods=["GET"])
@admins_only
def betatesters_list():
    bt_ids = get_betatester_ids()
    betatesters = Users.query.filter(Users.id.in_(bt_ids)).all() if bt_ids else []

    # Eligible candidates: regular, non-hidden users not already beta testers.
    candidates = [
        u
        for u in Users.query.filter(
            Users.type == "user", Users.hidden == False  # noqa: E712
        )
        .order_by(Users.name)
        .all()
        if u.id not in bt_ids
    ]

    return render_template(
        "betatesters.html", betatesters=betatesters, candidates=candidates
    )


@betatester_blueprint.route("/admin/betatesters/add", methods=["POST"])
@admins_only
def add_betatester():
    user_id = request.form.get("user_id")
    if user_id:
        # Only ever add a regular user; never touch an admin's role.
        user = Users.query.filter_by(id=user_id, type="user").first()
        if user and user.id not in get_betatester_ids():
            db.session.add(BetaTesters(user_id=user.id))
            db.session.commit()
            _clear_betatester_cache()

    return redirect(url_for("betatester.betatesters_list"))


@betatester_blueprint.route("/admin/betatesters/remove", methods=["POST"])
@admins_only
def remove_betatester():
    user_id = request.form.get("user_id")
    if user_id:
        record = BetaTesters.query.filter_by(user_id=user_id).first()
        if record:
            db.session.delete(record)
            db.session.commit()
            _clear_betatester_cache()

    return redirect(url_for("betatester.betatesters_list"))


def load(app):
    app.register_blueprint(betatester_blueprint)

    with app.app_context():
        db.create_all()

    app.jinja_env.globals.update(is_betatester=is_betatester)
    # The admin menu link comes from config.json (the "Plugins" dropdown);
    # no need to also register a top-level menu bar item.
    _install_betatester_gate_bypass()
