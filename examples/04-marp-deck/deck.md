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
You already have slides. framedown turns this Marp deck into a narrated video, and these presenter notes become the voice.
-->

---

<!-- _transition: slide -->
## Why a video?

- Watch anytime
- Same story, every time
- Easy to share

<!--
A video works when you cannot be in the room. It tells the same story every time, and anyone can watch it whenever they like.
-->

---

<!-- _backgroundColor: #0f3d3e -->
<!-- _color: #f5f5f5 -->
## What carries over

- Headings and lists
- Code and tables
- Notes become narration

<!--
The import keeps your headings, lists, code and tables. Local directives such as background colors carry over, and presenter notes turn into narration.
-->

---

## Two commands

```bash
framedown import marp deck.md -o video.md
framedown render video.md
```

<!--
It takes two commands. Import the deck, then render the video it writes.
-->

---

<!-- _class: lead -->
# Thank you

<!--
That is all. Try it with your own deck.
-->
