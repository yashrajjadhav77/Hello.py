/**
 * What changed in each version of the phone app, newest first. It ships inside the app, so
 * "What's new" works without internet. A test fails when the app's version has no notes here.
 */
export type Notes = { version: string; items: [title: string, text: string][] };

export const NOTES: Notes[] = [
  {
    version: '1.1.2',
    items: [
      ['“Hey Jarvis” with the app closed', 'The background ears now pause while the app is on screen and come back when it goes away. Settings, Voice and language, Wake word in the background says if Android allows it, and opens the switch.'],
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
      ['Updates', 'Jarvis now updates itself from this repo’s releases — tap the prompt when a new version is out.'],
    ],
  },
  {
    version: '1.0.8',
    items: [
      ['New holo look', 'An amber particle globe — wavy strands, a bright core and two orbit rings — and it moves.'],
      ['“Hey Jarvis” in the background', 'Say it with the app closed: Jarvis says “Yes Sir” and opens for your command.'],
      ['Share to Jarvis', 'Share text from any app and pick Jarvis.'],
      ['Default assistant', 'Pick Jarvis in Android’s Settings, Default apps, Digital assistant app.'],
      ['Meeting notes', '“start meeting notes” collects what is said; “stop meeting notes” summarises it.'],
      ['Scheduled automations', 'On the PC: “every weekday at 8, read me the headlines”.'],
      ['British voice', 'Jarvis speaks with a calm British voice.'],
    ],
  },
  {
    version: '1.0.7',
    items: [
      ['Routines', 'One phrase does several things. Say “When I say movie time, volume 40 and open Netflix”. Then just say “Movie time”.'],
      ['Teach Jarvis a task', 'Say “Let me teach you to …” and do it once in any app. Jarvis repeats it when you ask, without an AI. It asks before it sends, buys or deletes, and never learns passwords.'],
      ['Pilot with only a Google key', 'When Google’s first AI is overloaded, Pilot asks a second one.'],
      ['Clearer errors', 'Pilot says which error stopped it.'],
      ['Fixed', 'Jarvis no longer reads its own rules out loud.'],
    ],
  },
  {
    version: '1.0.6',
    items: [
      ['Updates from inside the app', 'Jarvis tells you when a new version is out and installs it when you say so. Look yourself in Settings, About and help.'],
      ['New Settings', 'Every topic has its own page. Your AI keys are under AI and keys.'],
      ['The voice you choose', 'Male or female now also applies when Jarvis speaks with your phone’s own voices.'],
      ['Your language', 'Jarvis answers in the language you speak, English or Hindi.'],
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
      ['Pilot', 'Tap the crosshair and say what to do. Jarvis taps and types for you.'],
      ['Safer keys', 'Your AI keys are encrypted on the phone.'],
    ],
  },
  {
    version: '1.0.1',
    items: [['Jarvis on your phone', 'Talk, type or show it something with the camera. On its own, or linked to your PC.']],
  },
];

const SEEN = 'jarvis.notes.seen';

/** The notes to show once after an update. A first install has nothing to compare, so it gets none. */
export function unseenNotes(version: string): Notes | null {
  const mine = version.split('-')[0];
  if (!mine || localStorage.getItem(SEEN) === mine) return null;
  const usedBefore = localStorage.getItem(SEEN) || localStorage.getItem('jarvis.setup') || localStorage.getItem('jarvis.settings');
  const notes = NOTES.find((n) => n.version === mine);
  if (usedBefore && notes) return notes;
  notesSeen(mine);
  return null;
}
export const notesSeen = (version: string) => localStorage.setItem(SEEN, version.split('-')[0]);
