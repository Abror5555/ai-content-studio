import type { Messages } from "./uz";

const en: Messages = {
  appName: "AI Content Studio",
  nav: { dashboard: "Home", images: "Images", videos: "Videos", planner: "Plan (Claude)", montage: "Editing", publish: "Publish", library: "Library", settings: "Settings" },
  common: {
    generate: "Generate", generating: "Generating...", save: "Save", delete: "Delete", cancel: "Cancel",
    loading: "Loading...", error: "Error", done: "Done", running: "Running", queued: "Queued",
    contentLanguage: "Content language", contentLanguageHint: "Text, voice and subtitles are created in this language",
    aspect: "Format", prompt: "Prompt", idea: "Idea", style: "Style", enhance: "Improve the prompt with Claude",
    enhanceNow: "Improve prompt", count: "Count", provider: "Provider", open: "Open", download: "Download",
    select: "Select", selected: "Selected", empty: "Nothing here yet", seconds: "sec", upload: "Upload file",
    notConfigured: "Not configured", configured: "Configured", backendOffline: "Cannot reach the backend. Check the address in Settings.",
    useInMontage: "Add to editing", publish: "Publish", short: "Shorts (9:16)", long: "Long video (16:9)", square: "Square (1:1)",
  },
  dashboard: {
    title: "Content factory", subtitle: "From idea to YouTube and Instagram: images, video, editing and publishing in one place.",
    providers: "Connected services", recent: "Recent files", jobs: "Jobs", quickStart: "Quick start",
    qsImage: "Create an image", qsShort: "Plan a Short", qsMontage: "Edit a video",
  },
  images: { title: "Create images", subtitle: "With OpenAI (gpt-image-1) or Gemini", placeholder: "For example: an old Bukhara street at sunset" },
  videos: {
    title: "Short video (Veo)", subtitle: "Google Veo makes a 4-8 second clip", duration: "Duration", negative: "Avoid",
    costNote: "Veo is paid: every second of video is billed to your Google account.", placeholder: "For example: a small robot running across a meadow at sunrise",
  },
  planner: {
    title: "Video plan with Claude", subtitle: "Write a topic: Claude splits it into scenes, Veo makes each one, and editing runs automatically.",
    topic: "Topic", targetLength: "Approximate length", makePlan: "Make a plan", scenes: "Scenes", narration: "Text / voice", onScreen: "On-screen text",
    transition: "Transition", generateAll: "Generate all scenes and edit", burnSubs: "Burn subtitles into the video", music: "Background music (optional)",
    estimate: "Total for Veo: {n} sec of video", placeholder: "For example: a short video about the 5 oldest monuments of Bukhara",
  },
  montage: {
    title: "Editing", subtitle: "Order clips and images, pick transitions and render one video.", library: "Pick from the library", timeline: "Sequence",
    duration: "Duration (for images)", caption: "Subtitle", audio: "Audio", audioMode: "Audio mode", audioMix: "As background music", audioReplace: "Replace clip sound",
    volume: "Volume", render: "Render video", up: "Up", down: "Down", remove: "Remove", none: "None",
  },
  publish: {
    title: "Publish", subtitle: "Send to YouTube (Shorts and long videos) and Instagram", file: "File", youtube: "YouTube", instagram: "Instagram",
    titleField: "Title", description: "Description", tags: "Tags (comma separated)", privacy: "Visibility", private: "Private", unlisted: "Unlisted", public: "Public",
    asShorts: "As Shorts", forKids: "Made for kids", writeWithClaude: "Write text with Claude", summary: "Short summary of the video",
    uploadYoutube: "Upload to YouTube", publishInstagram: "Publish to Instagram", caption: "Caption",
    ytNote: "In an app that has not passed Google's audit, videos are uploaded as private, with a limit of about 6 a day.",
    igNote: "Requires an Instagram Business/Creator account, a Facebook page and a public backend address (PUBLIC_BASE_URL).",
    connected: "Connected", notConnected: "Not connected", connect: "Connect YouTube", disconnect: "Disconnect",
  },
  library: { title: "Library", all: "All", image: "Images", video: "Videos", audio: "Audio" },
  settings: {
    title: "Settings", uiLanguage: "App language", backendUrl: "Backend address", backendHint: "On a computer http://localhost:8000, on a phone your computer's IP (for example http://192.168.1.10:8000)",
    token: "Access key (APP_ACCESS_TOKEN)", defaultContentLanguage: "Default content language", saved: "Saved", test: "Test connection", ok: "Connected", keysNote: "API keys live only in the backend .env file, never in the app.",
  },
};
export default en;
