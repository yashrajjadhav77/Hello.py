/**
 * What changed in each version of the phone app, newest first. It ships inside the app, so
 * "What's new" works without internet. A test fails when the app's version has no notes here.
 */
export type Notes = { version: string; items: [title: string, text: string][] };

export const NOTES: Notes[] = [
  {
    version: '1.3.0',
    items: [
      ['No wake word — tap and talk', '“Hey ORION” and the background listener are gone. Tap the orb (or type) to talk; ORION never listens in the background.'],
      ['Security', 'A new Security page in Settings: set a PIN lock, hide ORION in the app switcher (screenshots blocked too), and lock again when you leave the app.'],
      ['About and help, tidier', 'The external links are gone; only the update check, what’s new and what you can say remain.'],
    ],
  },
  {
    version: '1.2.5',
    items: [
      ['Background “Hey ORION” fixed', 'The page kept the microphone while the app was off screen, so the background listener could not hear. The page now stops its ears when you leave the app, and the background listener takes the mic.'],
      ['Settings tells you what it hears', 'Voice and language now shows what the background listener is doing: listening, the last words it heard, and any recognizer error.'],
    ],
  },
  {
    version: '1.2.4',
    items: [
      ['Updates install now', 'The updater only trusted the old project’s GitHub address and refused this repo’s file, and its size limit was below the 530 MB APK. Both fixed — the update prompt works from now on.'],
    ],
  },
  {
    version: '1.2.3',
    items: [
      ['“Hey ORION” without tapping', 'On the phone, hands-free now starts the phone’s own ears by itself — the wake word works without tapping the orb.'],
    ],
  },
  {
    version: '1.2.2',
    items: [
      ['“Hey ORION” in the background works now', 'The background listener and Share to ORION were blocked by a missing permission — the app could not start them. Fixed.'],
    ],
  },
  {
    version: '1.2.1',
    items: [
      ['Updates now install over the old version', 'Every build is signed with the same key, so a new version updates ORION instead of asking you to uninstall it.'],
    ],
  },
  {
    version: '1.2.0',
    items: [
      ['ORION', 'Jarvis is now ORION, with a new ringed-star logo. Say “Hey ORION” to wake it — in the app and in the background.'],
      ['New icon', 'The ORION emblem replaces the old icon on the phone and the desktop.'],
      ['New app', 'The app id changed to com.orion.phone, so ORION installs next to the old app. Remove the old one after you move over.'],
    ],
  },
  {
    version: '1.1.2',
    items: [
      ['“Hey ORION” with the app closed', 'The background ears now pause while the app is on screen and come back when it goes away. Settings, Voice and language, Wake word in the background says if Android allows it, and opens the switch.'],
    ],
  },
  {
    version: '1.1.1',
    items: [
      ['Settings, tidier', 'The Conversation page and the Source code link are gone.'],
    ],
  },
  {
    version: '1.1.0',
    items: [
      ['Holographic display', 'A floating, tilted holo screen shows a reply in amber scan-lined text. Turn it on in Settings, Look and theme, or say “holo display”.'],
      ['Show anything on it', 'Say “show the time on the holo display” or “holo display: whatever you want” and it appears on the screen.'],
      ['Holo look on the desktop too', 'The Holo option is now in the PC Settings as well.'],
    ],
  },
  {
    version: '1.0.9',
    items: [
      ['Stock market analyser', 'Ask about any share or index — “how is Reliance doing?”, “analyse TCS”, “Nifty today”. Price, day change, 52-week band, volume; say “analyse” for returns, 20/50/200-day averages, RSI and trend.'],
      ['Updates', 'ORION now updates itself from this repo’s releases — tap the prompt when a new version is out.'],
    ],
  },
  {
    version: '1.0.8',
    items: [
      ['New holo look', 'An amber particle globe — wavy strands, a bright core and two orbit rings — and it moves.'],
      ['“Hey ORION” in the background', 'Say it with the app closed: ORION says “Yes Sir” and opens for your command.'],
      ['Share to ORION', 'Share text from any app and pick ORION.'],
      ['Default assistant', 'Pick ORION in Android’s Settings, Default apps, Digital assistant app.'],
      ['Meeting notes', '“start meeting notes” collects what is said; “stop meeting notes” summarises it.'],
      ['Scheduled automations', 'On the PC: “every weekday at 8, read me the headlines”.'],
      ['British voice', 'ORION speaks with a calm British voice.'],
    ],
  },
  {
    version: '1.0.7',
    items: [
      ['Routines', 'One phrase does several things. Say “When I say movie time, volume 40 and open Netflix”. Then just say “Movie time”.'],
      ['Teach ORION a task', 'Say “Let me teach you to …” and do it once in any app. ORION repeats it when you ask, without an AI. It asks before it sends, buys or deletes, and never learns passwords.'],
      ['Pilot with only a Google key', 'When Google’s first AI is overloaded, Pilot asks a second one.'],
      ['Clearer errors', 'Pilot says which error stopped it.'],
      ['Fixed', 'ORION no longer reads its own rules out loud.'],
    ],
  },
  {
    version: '1.0.6',
    items: [
      ['Updates from inside the app', 'ORION tells you when a new version is out and installs it when you say so. Look yourself in Settings, About and help.'],
      ['New Settings', 'Every topic has its own page. Your AI keys are under AI and keys.'],
      ['The voice you choose', 'Male or female now also applies when ORION speaks with your phone’s own voices.'],
      ['Your language', 'ORION answers in the language you speak, English or Hindi.'],
      ['Your own look', 'The neural orb is the default. Choose another in Settings, Look and theme, or say “humanoid mode” and “orb mode”.'],
      ['A quicker Pilot', 'It opens the app you name at once and no longer waits for a busy AI at every step. It also swipes through video feeds and does every part of a longer request.'],
      ['Fixed', 'The humanoid no longer stays black on phones short of memory, and the chat never claims it took a picture or sent a message.'],
    ],
  },
  {
    version: '1.0.4',
    items: [
      ['Pilot works inside apps', 'It taps, scrolls and writes, and asks before it posts, sends, buys or deletes.'],
      ['Answers without your PC', 'Weather, news and web search.'],
      ['Memory', 'Say “Remember that I park on level 3”. Later ask “Where did I park?”'],
      ['Timers, alarms and reminders', 'They also work when your clock app only takes alarms.'],
    ],
  },
  {
    version: '1.0.3',
    items: [['Instant commands', 'Alarms, timers, music, volume, flashlight, calls and opening apps, without an AI key.']],
  },
  {
    version: '1.0.2',
    items: [
      ['Pilot', 'Tap the crosshair and say what to do. ORION taps and types for you.'],
      ['Safer keys', 'Your AI keys are encrypted on the phone.'],
    ],
  },
  {
    version: '1.0.1',
    items: [['ORION on your phone', 'Talk, type or show it something with the camera. On its own, or linked to your PC.']],
  },
];

const SEEN = 'orion.notes.seen';

/** The notes to show once after an update. A first install has nothing to compare, so it gets none. */
export function unseenNotes(version: string): Notes | null {
  const mine = version.split('-')[0];
  if (!mine || localStorage.getItem(SEEN) === mine) return null;
  const usedBefore = localStorage.getItem(SEEN) || localStorage.getItem('orion.setup') || localStorage.getItem('orion.settings');
  const notes = NOTES.find((n) => n.version === mine);
  if (usedBefore && notes) return notes;
  notesSeen(mine);
  return null;
}
export const notesSeen = (version: string) => localStorage.setItem(SEEN, version.split('-')[0]);
