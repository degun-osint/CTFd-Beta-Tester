# CTFd Beta Tester Plugin

A plugin for CTFd that allows administrators to designate certain users as beta testers who can access challenges before the official CTF start time.

## Overview

This plugin was originally developed for [Oscar Zulu](https://oscarzulu.org) to facilitate challenge testing before competitions begin, and is now being offered to the broader CTF creator community.

## Features

- Designate users as beta testers who can access challenges before the CTF starts
- Beta testers keep regular user permissions — they are **never** promoted to admin and get no admin access whatsoever
- Beta testers play exactly like normal users, just earlier: their solves are recorded so prerequisite-gated challenges unlock and they can progress normally
- Their solves count during the beta window, so **clear the beta test data before the public CTF starts** (see Usage)
- Simple admin interface for managing beta testers
- Works with existing CTFd permission systems

## Installation

1. Create the plugin directory structure in your CTFd installation:
   ```bash
   mkdir -p /path/to/CTFd/plugins/betatester/templates
   ```

2. Copy the plugin files to the appropriate locations:
   - `__init__.py` → `/path/to/CTFd/plugins/betatester/`
   - `config.json` → `/path/to/CTFd/plugins/betatester/`
   - `betatesters.html` → `/path/to/CTFd/plugins/betatester/templates/`

3. Restart your CTFd instance to load the plugin.

## Usage

### Adding Beta Testers

1. In the CTFd admin panel, go to Admin → Beta Testers
2. Select a user from the dropdown list
3. Click "Add to Beta Testers"

### Removing Beta Testers

1. In the CTFd admin panel, go to Admin → Beta Testers
2. Find the user in the Beta Testers list
3. Click "Remove" next to their name

### Beta Tester Experience

- Beta testers can access and solve challenges before the CTF officially starts
- They play exactly like normal users (solves recorded, prerequisites unlock, files downloadable) — they simply get in early
- Beta testers cannot access any admin routes or features
- Beta testers appear as regular users to other participants

### Before going live: clear beta test data

Beta testers' early solves are real solves and will count once the CTF opens.
Before the public start, remove their progress (and optionally the accounts):

- Reset/delete the beta testers' solves in *Admin → Users* (per account), or
- Delete and recreate the beta tester accounts, or
- Wipe the relevant `solves`/`awards`/`unlocks` rows for those users via the DB.

Removing someone from the Beta Testers list only revokes early access — it does
**not** delete any solves they already recorded.

## Requirements

- CTFd v3.0.0 or higher

## Support the Developer

If you find this plugin useful for your CTF events, consider supporting the developer:

<a href='https://ko-fi.com/D1D11CYJEY' target='_blank'><img height='36' style='border:0px;height:36px;' src='https://storage.ko-fi.com/cdn/kofi1.png?v=3' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>


## License

This project is licensed under the GPLv3 License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request