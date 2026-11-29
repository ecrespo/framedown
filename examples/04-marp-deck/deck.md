---
marp: true
theme: default
paginate: true
footer: "framedown examples"
title: From slides to video
---

<!-- _class: lead -->
<!-- _transition: fade -->
# From slides to video

A Marp deck, imported by framedown

<!--
You already have slides. framedown turns this Marp deck into a narrated video, and the presenter notes you wrote for yourself become the voice. In the next minute you will see how the import works and what carries over.
-->

---

<!-- _transition: slide -->
## Why a video?

- Watch anytime
- Same story, every time
- Easy to share

<!--
A video works when you cannot be in the room. It tells the same story every time, it never forgets a slide, and anyone can watch it whenever they like, as often as they like.
-->

---

<!-- _backgroundColor: #0f3d3e -->
<!-- _color: #f5f5f5 -->
## What carries over

- Headings and lists
- Code and tables
- Notes become narration

<!--
The import keeps your headings, lists, code and tables exactly as you wrote them. Local directives such as this dark green background carry over, and every presenter note turns into narration.
-->

---

## Notes become narration

```markdown
# Quarterly review

<!--
Welcome everyone. This quarter went well.
-->
```

<!--
Here is how it works. Any HTML comment that is not a Marp directive is a presenter note. framedown reads it aloud, and the slide lasts exactly as long as the note takes to say.
-->

---

<!-- _transition: wipe -->
## Directives map

```text
_class            →  class
_transition       →  transition
_backgroundColor  →  bg
_color            →  color
```

<!--
Marp directives map to framedown directives. Class, transition, background color and text color are kept, so the video looks like your deck. Marp-only settings, such as page numbers, headers and footers, are left out.
-->

---

## Tips

- Short slides
- Full sentences in notes
- Snapshot before rendering

<!--
A few tips. Keep the slides short and put the full sentences in the notes, because people listen while they look. And take a snapshot before rendering, to check every slide in a second.
-->

---

## Two commands

```bash
framedown import marp deck.md -o video.md
framedown render video.md
```

<!--
It takes two commands. Import the deck, which writes and validates a framedown file, then render that file into a video with narration and subtitles.
-->

---

<!-- _class: lead -->
# Thank you

<!--
That is all. Try it with your own deck, and your slides will start talking.
-->
