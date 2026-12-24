# ADR 0027: A column of dates is read by a guided reader

- **Status:** Proposed 2026-12-24, in Sprint 1.5.10.2. Waits for the owner.
- **Context:** Published readers write words that are no dates (`alla 10`, `1851 573`) into columns of dates. The form says what kind of column it is and in which order a date stands there.
- **Decision:** For columns known to hold dates, `fin` may only write what is a date in one of the known orders, or nothing (`readers.Guide`, `date_norm.texts_of`). Raw text, the parts of the date and its source stay apart (`date_norm.Record`). A blank picture is sorted out before reading. Text columns are read as before.
- **Alternatives considered:** A better parser alone: +2.7 points on Swedish cells. Fields cut apart, printed rules painted over, tighter cuts: worse or no gain on development cells. A vote of three guided readers: +0.8 points, not certain, three times the cost. Fine-tuning: not excluded, and now has to beat this.
- **Evidence:** Swedish dates 78.0% to 86.0% (+8.1 [5.8, 10.6], none of 744 broken); Finnish 57.5% to 64.3% (+6.8 [4.4, 8.9], 74 mended, 8 broken). Not due to the wider search ([0037](../experiments/0037-dates-written-by-the-calendar.md)).
- **Consequences:** A wrong answer now always looks like a date. Review must rely on confidence and context, no longer on nonsense. Years 1780 to 1929 are allowed; other periods need another list.
- **Limitations:** Cells read before, one form of Swedish register, no page of Rotemansarkivet. Marks such as `?` or notes in a date column cannot be written.
