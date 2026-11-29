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

> [!SAY] This is a tour of what a single framedown scene can show. Every scene you are about to see is a few lines of Markdown, and the whole video lives in one file next to its images.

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

> [!SAY] Code blocks are highlighted for more than three hundred languages. With steps, the highlight moves through the code one range at a time: first the setup, then the loop, and finally the result. The other lines stay dimmed, so the viewer always knows where to look.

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

> [!SAY] Mermaid flowcharts are drawn by framedown itself, with no browser plugin and no network. Nodes appear one after another, and each link draws itself after the node it starts from. Decisions, rounded steps and circles are all supported.

---

<!-- layout: bars, duration: auto, transition: slide 0.8 -->
# Render time per format
| Format | Seconds |
| --- | --- |
| GIF | 9 |
| WebM | 14 |
| MP4 | 11 |

> [!SAY] A plain Markdown table of labels and numbers becomes an animated bar chart. The bars grow from zero, and the values are printed next to them, so nobody has to guess.

---

<!-- layout: line, duration: auto, transition: wipe 0.8 -->
# Weekly renders
| Week | Renders |
| --- | --- |
| W1 | 12 |
| W2 | 18 |
| W3 | 15 |
| W4 | 24 |

> [!SAY] The line layout reveals a trend over time, drawing the line from left to right. Add up to three number columns, and each one becomes its own series in a different color.

---

<!-- layout: donut, duration: auto, transition: zoom 0.7 -->
# Where the time goes
| Step | Share |
| --- | --- |
| Capture | 62 |
| Encode | 28 |
| Audio | 10 |

> [!SAY] A donut chart shows the parts of a whole. The arcs are drawn one after another, and the legend lists every share with its percentage.

---

<!-- layout: quote, duration: auto, transition: fade 0.8 -->
> Simple things should be simple, complex things should be possible.

Alan Kay

> [!SAY] The quote layout sets a quotation large, with its attribution below. It is a good way to pause between two dense scenes.

---

<!-- layout: split, duration: auto, transition: slide 0.8 -->
## Split
# Text beside a picture
- Words here
- Visual there

![A Mandelbrot fractal](assets/fractal.jpg)

> [!SAY] The split layout puts text on one side and a visual on the other. The visual can be an image, a clip, a chart or a diagram. Add the class reverse, and the two sides swap places.

---

<!-- layout: media, duration: auto, transition: wipe 0.8 -->
![A Mandelbrot fractal](assets/fractal.jpg){kenburns=in}

> [!SAY] Images can fill the whole frame. Add Ken Burns, and the picture slowly zooms in, zooms out, or pans to one side, which brings a still photo to life.

---

<!-- layout: list, duration: auto, transition: zoom 0.7 -->
## Motion
# Transitions and entrances
- cut · fade · slide
- wipe · zoom
- rise · blur

> [!SAY] Between scenes you can cut, fade, slide, wipe or zoom. Inside a scene, every element enters on its own: it can rise, blur in, zoom or wipe, one after another, so the eye follows the order you wrote.

---

<!-- layout: split, duration: auto, transition: slide 0.8, class: reverse -->
## Reverse
# Picture first
- Same scene
- Sides swapped

![A Mandelbrot fractal](assets/fractal.jpg)

> [!SAY] Here is the same split layout with the class reverse. The picture now comes first, and the text follows it.

---

<!-- layout: media, duration: auto, transition: fade 0.6 -->
![Zooming into the Mandelbrot set](assets/zoom.mp4){duration=3 muted loop}

> [!SAY] Video clips play inside a scene. framedown extracts their frames once and shows them frame by frame, so every render of this file gives exactly the same video.

---

<!-- layout: stat, duration: auto, transition: zoom 0.7, enter: zoom -->
## Layouts
# 11
Every one of them in this video.

> [!SAY] That is all eleven layouts, plus transitions, enter effects and burned captions like the ones you are reading now. Copy this file, change the words, and make it yours.
