# Spreadsheet

The numbers of the line, typed into a plain spreadsheet as they are said: the selection jumps to a cell, the text
appears letter by letter (and in the formula bar), a range is selected and a total is summed, a cell turns green
or red. It feels like watching someone do the maths on their laptop, which makes money talk concrete and believable.

## 1. What makes it this style

- **A real-looking but brandless app** (`K.sheetApp`): a window with a file name, a name box and formula bar,
  column letters, row numbers and a light grid. No product logo, no ribbon of tools.
- **Typing, not appearing** (`S.type`): text types in at a quick human pace; numbers right-aligned, words left.
- **The selection** (`S.select`): a blue frame that jumps to the active cell or stretches over a range.
- **Formulas** shown in the formula bar (`formula: "=SUM(B2:B4)"`) when the total is typed.
- **Cell colour** (`S.fill`): green for good totals, red for over budget, a pale header row.
- **A slow push-in** (`S.push`) across the clip, like an edited screen recording.

What it is not: not a chart (that is Data story), not a fake screenshot of a real app's interface, not a
dense sheet full of tiny numbers.

## 2. Ground and layout

- `const S = K.sheetApp({ cols, rows, file, widths })` first: the desk ground (marked `data-ground`) and the window.
- Columns are 0-based (A = 0), rows 1-based. Row 1 is the header. Keep to 2-3 used columns and 3-6 used rows,
  so the text can be 34-40 px.
- Layouts: **a list and its total** (template `budget`); **two options side by side** (columns B and C, the
  better one filled green); **a formula that explains** (one row: price × quantity = total, the formula in the bar);
  **a running balance** (amounts typed down, the balance column following).

## 3. Colour

| Role | Hex |
|---|---|
| desk / window | `#E9EBEE` / `#FFFFFF` |
| text / header text | `#202124` / `#5F6368` |
| selection | `#2F6FEB` (frame), its fill at 8% |
| good: text / fill | `#188038` / `#E6F4EA` |
| bad: text / fill | `#D93025` / `#FCE8E6` |
| note fill | `#FEF7E0` |

## 4. Type

- Inter 400 for cells (34-40 px), 600 for headers and totals; the formula bar 24 px.
- Write what a person would type: "Rent", "15,000", "Total / month", "=SUM(B2:B4)". Units in the header
  ("Amount (₱)"), not in every cell.

## 5. How things move

- **Type**: 24-30 letters a second; the label first, then its amount 0.15 s after it finishes.
- **Select**: the frame jumps between cells in 0.18 s; before a total, it stretches over the range being summed.
- **Fill**: a cell's colour fades in (0.25 s) as its total is typed.
- **Push-in**: the whole window scales from 0.92 to 1 over the clip, slow and even.
- Each row is typed on the word that names it; the total on the word that says it.

## 6. Signature moves, and the lines they suit

- **List and total** (template `budget`). Suits: monthly costs, a trip budget, what something really costs.
- **Option A vs B**: two columns typed in turn, the cheaper total filled green. Suits: comparisons, "which is better".
- **The formula reveal**: one formula typed in the bar, the answer appearing in the cell. Suits: "if you save X a
  month for Y months", interest, unit prices.
- **Red flag**: a balance typed down until a cell turns red. Suits: overspending, running out of money.

## 7. Mistakes to avoid

- Too many rows or columns: the text gets small. 3-6 rows.
- Numbers that do not add up: totals must be the real sum of what is typed.
- Branding a real app (its logo, colours, toolbar): the window stays neutral.
- Typing everything at once at the start: each row waits for its word.
- Text appearing without typing: everything is typed.

## 8. Card layouts

- **9:16 edit**: the card plays above the speaker; keep the used rows in the upper 80% of the canvas (the window's
  empty rows can sit lower).
- **16:9 edit**: use the whole canvas.
- **Full frame** (`mode: full`): a tall window with 2 columns; keep the 9:16 safe zone (10% each side, 12% top,
  20% bottom) free of typed cells.
