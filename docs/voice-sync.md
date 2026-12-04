# Pushing voice assistant settings to every panel

One panel's voice setup (the Kitchen Apolosign) should reach every other
panel from Panel Fleet, instead of being copied by hand.

## Why it did not work

Panel Fleet's fleet rules (`ks_rules.py`) were a port of Kiosk Satellite
2026.9.87. The panels run 2026.12.2, and the voice settings moved since.
Of the 113 voice keys on the Apolosign:

| Keys | What happened | Now |
| --- | --- | --- |
| 65 in Voice Satellite (engines, wake word, realtime instructions, model, voice) | Already traveled with the **Voice Satellite** category. | Unchanged. |
| 5: the four realtime API keys and the MCP token | Rode along with the category, with no switch. | A credential switch each, as on a panel. |
| 11 `voice.timer_*` | In the **Timers** category, which Panel Fleet did not know: dropped at Import. | Timers is a category. |
| 6 `led.voice.*` | **LED Control** is not a fleet category in Kiosk Satellite either. | A Panel Fleet category of its own, off by default. |
| 4 excluded by default (`audio.assistant_volume`, `audio.adaptive_volume_assistant`, `voice.mute`, `voice.tts_output`) | The room's own. | Unchanged: take them off a profile's Excluded list to send them. |
| 22 per device (`voice.wake_words`, the fine tunes, echo cancellation, mic gain, `*_validated`) | A follower refuses them whoever sends them. | Unchanged, on purpose. The wake word itself travels as `voice.wake_word_1`, which is not per device. |

Two bugs sat on top of that:

- **The model was dropped.** A follower checks a select against its
  options, and a provider's model list is fetched only once the panel has a
  working key. Key and model arrive in one push, so `gpt-realtime-2.1` was
  refused (the built-in list has `gpt-realtime` and `gpt-realtime-mini`),
  and the follower still reported the push as applied, so it was never sent
  again.
- **Nothing stopped `__set__`.** That is what a panel's `/api/settings`
  shows for a secret that is set. Import reads real values from
  `/api/config/export`, but a value pasted in by hand or by a script went
  out as the key.

## The change

Panel Fleet (this branch, 0.4.9):

- `ks_rules.py` follows Kiosk Satellite 2026.12.2: the categories
  (Navigation, Ground Control, Alarms, Calendar, Timers), the voice keys as
  credentials, the default exclusions, and the settings that follow another
  one (`fleetFollowsKey`). LED Control is added on top.
- `__set__` is never a value: not read at Import, not saved from the
  editor, not sent in a push.
- A profile saved before the voice keys had switches keeps sending them
  where it syncs Voice Satellite, as Kiosk Satellite does on upgrade. A
  new profile leaves them off.

Kiosk Satellite (branch `fleet-voice-sync`, one condition in
`SettingsManager.setFromJson`): a provider's Model or Voice is accepted on
import whether or not the list has loaded. The settings page already shows
a value its list does not have.

No page changed: the profile and settings pages draw their categories,
credentials and rows from what the server lists.

## Using it

1. Install the Kiosk Satellite build with the model fix on the panels.
   Without it everything but the model arrives.
2. Update the add-on, then **Fleet → Import** from the Kitchen panel. That
   takes every fleet setting from it, not only voice.
3. In the profile the panels use, switch on **Timers**, **LED Control** if
   wanted, and **OpenAI API key** (already on for a profile saved earlier
   that syncs Voice Satellite).

Each panel then validates the key itself (about 3 seconds after it
arrives) and its Assistant select offers OpenAI once that passes.

## Left out

- Importing only the voice categories from a panel. Import still replaces
  every fleet value.
- Moving untouched Excluded lists to the new default. A stored profile
  keeps the list it has.
- Plugin secrets as a credential: Panel Fleet does not sync plugins.
