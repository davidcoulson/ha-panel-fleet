# Changelog

## 0.4.10

- **A panel with no Home Assistant device no longer makes Panel Fleet walk every sensor every 5 minutes.** Panels such as projectors and Echos are looked for again only at the regular 30-minute walk. A newly found panel, or one that moved to another address, is still looked for within 5 minutes.

## 0.4.9

- **Home Assistant is asked to walk every sensor every 30 minutes, not every minute.** Matching panels to their Home Assistant devices loops over every sensor, and each loop leaves Home Assistant holding the states it touched, which lengthened its garbage-collection pauses. Between walks only each panel's page sensor is read. A panel not matched yet, or one that moved to another address, is looked for again after 5 minutes; until then it shows no dashboard rather than another panel's. A page sensor that disappears drops its link. A panel matched to a different Home Assistant device than before (two panels swapping addresses) waits for a second walk to agree. A failed walk waits 5 minutes before the next try, and one page sensor that fails no longer holds up the others.

## 0.4.8

Fixes from a review of the whole add-on.

- **A settings page with nothing to show no longer crashes** the page (a missing import), which also stopped navigation and polling from starting.
- **Refresh picks the newest fork build.** Two members on the same release but different `-djc-` builds no longer leave the older one as the definitions source.
- **Turning off wake word mirroring stops a sync already under way**, so it can no longer delete a member's models after you switched it off.
- **A hidden or removed page puts Home Assistant's sidebar back as it was**, including its expanded state after the overlay.
- **An APK's manifest is size-capped while it is read**, so a crafted upload cannot exhaust the add-on's memory.

## 0.4.7

- **Inside Home Assistant the sidebar is 256px wide, like Home Assistant's own, on a white (card-coloured) background.**

## 0.4.6

- **The Home Assistant button lays Home Assistant's sidebar over the page** on a wide screen, on a dimmed scrim, instead of docking it beside the Fleet sidebar. Click the scrim, the page, or the button again to close it.
- **Inside Home Assistant the sidebar follows its look**: flat one-line rows with a plain icon, the selected row tinted, plain group headings, and Home Assistant's own accent colour.

## 0.4.5

- **The Home Assistant button now slides Home Assistant's sidebar over the page** instead of leaving it, like Music Assistant's. On a wide screen the docked sidebar comes back until you press inside the page again. Exit to Home Assistant still leaves the page.

## 0.4.4

- **A pinned Home Assistant button** in the sidebar's foot, inside Home Assistant, like Music Assistant's. It restores Home Assistant's sidebar and returns to it. The Exit to Home Assistant item stays in the Fleet group.

## 0.4.3

- **Fixes the page opening as a blank strip beside a narrow sidebar inside Home Assistant.** Home Assistant 2026.11 replaced its sidebar drawer, so hiding its sidebar left 256px of empty space and squeezed the page. The page now fills the window again, with Exit to Home Assistant to get back.

## 0.4.2

A dependency security release.

- **aiohttp 3.14.3 to 3.14.5**, which fixes the published cookie, request-smuggling and resource-exhaustion advisories.
- **Base image moves to `3.13-alpine3.24`** (Python 3.13 on the current Alpine branch). Alpine 3.22 is past community support. The image rebuilds on update.

## 0.4.1

A security and reliability release, from a review of the whole add-on.

- **A member's address is pinned.** Anything on the network can announce a panel's id over mDNS, so an announcement from another address no longer moves a member: its fleet token, the panel password and admin sessions only ever go to the address it joined at. The Fleet page shows **Announced at …** on that member with **Use this address**, which moves it once confirmed. A panel that gets a new DHCP lease reads offline until then; a DHCP reservation avoids it.
- **A panel's own `ip` no longer moves it.** The address that answered the poll is the one kept.
- **Import and Refresh definitions check who answers.** A panel whose address now belongs to another kiosk is refused, and a member is read at its pinned address. Refresh without a panel named reads only from a member, never from whatever announces the newest version.
- **The Panels table escapes a panel's reported screen size.** A device on the network could otherwise put HTML into the page, which runs in Home Assistant's own origin.
- **Calls from the host's loopback need the local key.** The add-on runs on the host network, so every host-network process and add-on shares that address. A call from there must carry `X-Panel-Fleet-Key`, kept in the add-on's private `/data/local_api_key`. Ingress is unchanged.
- **Agents are never updated on a stale installer check.** A failed read before the install now counts as unknown, so the install is skipped rather than risking Android's confirmation on the projector. Discovery's agent flag counts only from the member's own address.
- **Uploads and installs no longer overlap.** An install waits while an APK uploads, and an upload is refused while an install runs.
- **Keep members on this version retries a failed install**, up to three times per APK. A refusal from the panel is not retried.
- **Status checks from Updates run under the fleet's lock**, so they no longer race a sync on the same member.
- **Wake word mirroring finishes removals.** A member is in step only once every removal has landed; a failed one is tried again at the next check.
- **Wake word uploads keep to themselves.** Each upload stages in its own folder, and files a model does not use are listed as refused rather than dropped silently.

## 0.4.0

- **Updates**, a new page in the Fleet group: upload Kiosk Satellite APKs and install them on the members, as a panel leader's **Install on the fleet** does. Panel Fleet reads each APK's version and ABIs from the file and keeps one per ABI (arm64-v8a for the wall panels, armeabi-v7a for the projectors and other 32-bit boxes, or a universal one); each member gets the one its own ABIs take, read from its remote admin. The APK is streamed to each member's upload endpoint with its fleet token, one member at a time, then installed there, with progress and the member's own answer per row. **Keep members on this version** sends a member its APK whenever it falls behind.
- **Agents are never woken by an update.** An agent's installer is checked before the upload and again before the install; one that would need Android's on-screen confirmation is skipped as **Needs adb/Shizuku**. Start the update helper over adb, or turn on Shizuku updates, on a projector to update it from here.
- **Add by IP** on the Fleet page: find a kiosk mDNS cannot see by its address and port, then invite it. It is listed on Panels from then on.
- **Accept remotely using the panel password**: Panel Fleet can accept an invitation for a panel through its remote admin (Kiosk Satellite's `fleetAccept`), after checking the invitation waiting there is its own. Nothing shows on the panel's screen. On by default for agents; **Accept for it** does the same for an invitation already sent.
- **Wake word models**, a new page: hold a set of custom wake word models (uploaded and checked like a panel checks them) and mirror it, by checksum, on every member whose profile syncs Voice Satellite. Off until switched on, never with an empty set, and **Compare** shows what it would send and remove first.
- An agent gets the **Updates only** profile by default when invited.
- The panel password, fleet tokens, admin sessions and invitation nonces are kept out of the add-on log.

## 0.3.3

- The sidebar entry uses the tablet-dashboard icon again.

## 0.3.2

- **The portal fills the window.** While the fleet page is on screen, Home Assistant's own sidebar is hidden (and, on a phone, the title bar above the page), so it reads like a panel's own admin. It is a temporary style only: Home Assistant's docked-sidebar preference is never touched, and the sidebar comes back on **Exit to Home Assistant**, when the page is left or reloaded, and whenever the page is not on screen. A watcher in Home Assistant's window puts it back even if the page cannot.
- **Exit to Home Assistant**, the last item of the Fleet group, returns to Home Assistant's default page with its sidebar. It only shows inside Home Assistant.
- **The menu is grouped like a panel's**: Fleet (Panels, Fleet, Profiles), then the settings under Home Assistant, Display, Media & Cameras, Kiosk and System, as a panel's remote admin groups them. Each heading folds its group, remembered in the browser.
- On a phone, settings search results show in the menu itself, in place of the list, as on a panel.

## 0.3.1

- Each panel is given the leader's address on its own network. Home Assistant sits on more than one network, and replies follow its default route, so a panel on the IoT network is told the IoT address and a panel elsewhere the main one. The fleet list used to carry one address for everyone, picked from whichever panel came first.

## 0.3.0

- **Panel Fleet leads the Kiosk Satellite fleet.** It takes the place of the panel that led: it invites panels (the invitation is accepted on the panel's own screen), keeps one set of fleet settings, and pushes each member what its profile allows over Kiosk Satellite's own fleet protocol — the same revision fingerprint, version gate, member directory and never-synced rules as a panel leader, ported from Kiosk Satellite 2026.9.87. Panels need nothing new.
- **Fleet settings, styled like a panel.** The page is rebuilt on the Kiosk Satellite remote admin's own stylesheet: the rail, cards, switches, sliders and second-level pages. One page per category a leader can push, drawn from the definitions of a panel you import from, with the rows the Default profile leaves at home marked. **Import from panel** reads the definitions and values (credentials included); **Refresh definitions** moves them to a newer version and keeps your values.
- **Profiles** as on a panel: Default (editable), Updates only, and your own, each with categories, credentials, the dashboard and excluded settings.
- **Fleet** lists every panel with its place in the fleet (Not in fleet, Invited – confirm on the panel, Member, Declined, Left) and its sync state (In sync, Syncing, Needs update to …, Offline, or the panel's own error), with Invite, Remove, a profile per member and Sync now.
- The sidebar entry is now **Kiosk Satellite** with `mdi:satellite-variant`, and the page's header reads Kiosk Satellite · Fleet, like a panel's admin. Administrators only.
- New options: **panel_password** (the panels' remote admin password, used only to read the settings definitions) and **fleet_port** (default 2330, where panels check an invitation came from this leader; only the leader's identity is served there).
- The add-on now holds secrets — the panels' admin password, each member's fleet token and the fleet's credentials — in `/data`, which Home Assistant backs up. No page ever receives them. See DOCS.
- ha-paneld is no longer supported: no discovery, polling or mention of it. Panels it found are dropped from the list.
- A panel with HTTPS on is polled over HTTPS.
- Not yet: custom wake word models and fleet updates are not pushed from Panel Fleet.

## 0.2.3

- A Kiosk Satellite running in agent mode is tagged **Agent** (from its mDNS record), and its Display and Dashboard columns read "—": an agent shows no dashboard, so its screen size is not a fact about one. Everything else — version, network, platform, uptime, the details drawer — is unchanged, because that is exactly what an agent is there to report.
- Needs Kiosk Satellite build `2026.9.81-djc-2026.09.25.08` or newer, which is what advertises `agent=1`.

## 0.2.2

- Nothing that is one string wraps any more: the `.local` name, the version and its fork build, and the Wi-Fi channel/signal/speed each stay on their own line. A long dashboard path ends in an ellipsis with the whole path in its tooltip.
- The page is wider, so the table no longer scrolls sideways and hides the details chevron. Screen dpi moved from the Display column into the details, where it does not cost a column its width.

## 0.2.0

- The filters are one dropdown, laid out like the ESPHome dashboard's: a search box on its own, then **Filters** with a section per question — Status, Software, Platform, Android, Network and Needs attention — each listing the values the fleet actually has, with counts. Tick several inside a section to widen, across sections to narrow.
- A WebView is only marked as behind when another panel **on the same Android version or older** runs a newer one. Android 8.1 stops at WebView 138, so those panels are no longer flagged for standing still where the road ends.
- A panel's name keeps its open-in-new icon on the same line.

## 0.1.9

- **Platform** is a column of its own: model, Android version and the system WebView. The panel column keeps the name, the `.local` address under it, and which software it runs.
- **Showing** is now **Dashboard**.
- Filters above the table: a search over name, model, address, version and dashboard, plus status, software, version and "WebView behind the fleet". They are remembered per browser, and the summary says how many of the fleet are shown.

## 0.1.8

- The add-on's own version sits beside the title, so a stale page can be told from an update that did not take.
- The page itself is no longer cached. The sidebar holds it in a long-lived frame, where a cached copy could outlive several updates.

## 0.1.7

- Display and Network are columns of their own. The panel column keeps the name, model, Android version and WebView; the address moved under Network, beside how the panel reaches it.

## 0.1.6

- A Wi-Fi panel says which band and channel it is on: "Wi-Fi 5 GHz · ch 60 · −45 dBm · 432 Mbps". Needs Kiosk Satellite build `2026.9.77-djc-2026.09.22.09` or newer.

## 0.1.5

- Every panel row now carries its display (size, orientation and, when it is turned, by how much), its system WebView and how it is on the network — Ethernet, or Wi-Fi with signal and link speed.
- A WebView older than the best-updated panel in the fleet is marked, so the odd panel rendering a dashboard differently is one glance away.
- The chevron at the end of a row opens everything a panel reports: display and dpi, Android version, API level and build, WebView package, network, memory, storage, CPU, how long the device has been up beside the app, and battery where there is one.
- Kiosk Satellite panels need build 2026.9.77-djc-2026.09.22.07 or newer for the WebView, network and device-uptime rows; ha-paneld reports its own from its info page.

## 0.1.4

- Sidebar icon is now `mdi:monitor-dashboard`, so it is not mistaken for Panel Assistant's `mdi:tablet-dashboard`.

## 0.1.3

- An icon and logo for the add-on store.

## 0.1.2

- An offline panel says how long ago it was last seen: "last seen 3h ago", or "2d ago" past a day.

## 0.1.1

- The panels now show the page they are on: the add-on reaches Home Assistant (its container start no longer drops the Supervisor token).
- A newly found panel is checked at once instead of at the next scan.
- The admin link is an open-in-new icon after the panel name, as in the ESPHome dashboard.

## 0.1.0

- First release: mDNS discovery of Kiosk Satellite and ha-paneld panels, online status, version against the latest release, the page each panel is showing, and a link to each panel's admin page.
