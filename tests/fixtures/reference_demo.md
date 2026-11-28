---
framedown: 1
title: Markdown → vídeo con framedown
lang: es
size: 1920x1080
fps: 30
theme: midnight
transition: fade 0.6
duration: 4
---

<!-- layout: title, duration: 4, enter: blur -->
## Demo · framedown
# Markdown → vídeo
Escribes escenas como en Marp. framedown las renderiza a MP4.

---

<!-- layout: list, duration: 5, transition: slide 0.8 -->
## Cómo funciona
# Una escena por `---`
- Encabezado: tamaño, fps, tema, transición
- Directivas en comentarios HTML: `duration`, `layout`
- El compilador genera HTML con un runtime de animación
- Playwright captura cada cuadro y ffmpeg lo codifica

---

<!-- layout: code, duration: 6, transition: wipe 0.9 -->
## El fuente
```markdown
---
framedown: 1
transition: fade 0.6
---
<!-- layout: stat, duration: 4 -->
# 30 fps
Cada cuadro es un seek de la línea de tiempo
---
<!-- layout: bars -->
| Título | 4 |
```

---

<!-- layout: stat, duration: 4, transition: zoom 0.7, enter: zoom -->
## Determinista
# 30 fps
Cada cuadro es un `seek(t)` de la Web Animations API en Chromium headless.

---

<!-- layout: bars, duration: 5, transition: slide 0.8 -->
## Datos reales de este vídeo
# Segundos por escena

| Escena | Segundos |
|---|---|
| Título | 4 |
| Cómo funciona | 5 |
| El fuente | 6 |
| Determinista | 4 |
| Este gráfico | 5 |
| Resultado | 4 |

---

<!-- layout: title, duration: 4, transition: wipe 0.9, enter: rise -->
## Resultado
# Un `.md`, un MP4
`framedown render reference_demo.md`