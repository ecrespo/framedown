# Delta spec — translator errors

## API §B error table — ADDED
| FD-E402 | Translator failed (exit status, invalid JSON, wrong number of texts or timeout) |

## API §A Python — ADDED
`framedown.TranslationError(FramedownError)`, exit code 4.
