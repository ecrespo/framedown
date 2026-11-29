---
framedown: 1
title: framedown feature showcase
lang: en
size: 1920x1080
fps: 30
theme: midnight
transition: fade 0.6
enter: rise
duration: 5
captions: burn
---

<!-- layout: title, duration: auto, enter: blur -->
## framedown examples
# Feature showcase

> [!SAY] A quick tour of what a framedown scene can show.

---

<!-- layout: code, duration: auto, transition: slide 0.8 -->
## Code steps
```python {steps="1-2,4-5,7"}
def fib(n):
    a, b = 0, 1

    for _ in range(n):
        a, b = b, a + b

    return a
```

> [!SAY] Code blocks are highlighted, and steps walk through the lines one range at a time: first the setup, then the loop, and finally the result.

---

<!-- layout: mermaid, duration: auto, transition: wipe 0.8 -->
## Mermaid
```mermaid
flowchart TD
  A([Idea]) --> B[Write video.md]
  B --> C{Looks right?}
  C -->|yes| D((Render))
  C -->|no| E[Snapshot again]
```

> [!SAY] Mermaid flowcharts are drawn by framedown itself. Nodes appear in order, and the links draw after them.

---

<!-- layout: bars, duration: auto, transition: slide 0.8 -->
# Render time per format
| Format | Seconds |
| --- | --- |
| GIF | 9 |
| WebM | 14 |
| MP4 | 11 |

> [!SAY] A table of labels and numbers becomes an animated bar chart.

---

<!-- layout: line, duration: auto, transition: wipe 0.8 -->
# Weekly renders
| Week | Renders |
| --- | --- |
| W1 | 12 |
| W2 | 18 |
| W3 | 15 |
| W4 | 24 |

> [!SAY] The line layout reveals a trend over time. Add up to three number columns for more series.

---

<!-- layout: donut, duration: auto, transition: zoom 0.7 -->
# Where the time goes
| Step | Share |
| --- | --- |
| Capture | 62 |
| Encode | 28 |
| Audio | 10 |

> [!SAY] A donut chart shows the parts of a whole, drawn one arc after another.

---

<!-- layout: quote, duration: auto, transition: fade 0.8 -->
> Simple things should be simple, complex things should be possible.

Alan Kay

> [!SAY] The quote layout sets a quotation large, with its attribution below.

---

<!-- layout: split, duration: auto, transition: slide 0.8 -->
## Split
# Text beside a picture
- Words here
- Visual there

![A Mandelbrot fractal](assets/fractal.jpg)

> [!SAY] The split layout puts text beside a visual. Add the class reverse to swap the sides.

---

<!-- layout: media, duration: auto, transition: wipe 0.8 -->
![A Mandelbrot fractal](assets/fractal.jpg){kenburns=in}

> [!SAY] Images can fill the frame, and Ken Burns slowly zooms or pans them.

---

<!-- layout: media, duration: auto, transition: fade 0.6 -->
![Zooming into the Mandelbrot set](assets/zoom.mp4){duration=3 muted loop}

> [!SAY] Video clips play inside a scene, frame by frame, so renders stay deterministic.

---

<!-- layout: stat, duration: auto, transition: zoom 0.7, enter: zoom -->
## Layouts
# 11
Every one of them in this video.

> [!SAY] That is all eleven layouts. Copy this file and make it yours.
