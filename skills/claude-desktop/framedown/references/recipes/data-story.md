# Recipe: data story

Shape: question → the number → the comparison → why → takeaway.

```markdown
<!-- layout: title -->
## Q3 report
# Where did the time go?

---

<!-- layout: stat, transition: wipe 0.8 -->
# 38%
Of build time is waiting on tests.

---

<!-- layout: bars, duration: 6 -->
# Minutes per build
| Step | Minutes |
| --- | --- |
| Install | 4 |
| Tests | 11 |
| Package | 3 |
| Deploy | 2 |
```

Keep 3–7 bars, numbers only in the value column, the unit in the headline. Snapshot the bars
scene at `.mid` and `.end` to see the grown bars.
