# Make the page answer its question

A page answers one question for one reader. Decide the form from that question and the data, every time; the last page's outline answered another question.

1. **Write the question.** One line, in the reader's words, and what they will do with the answer. Put it on the page (`question` in a [brief kit](brief-kit.md) spec). If one sentence answers it, send the sentence instead of a page.
2. **Pick the picture.** If the reader could see one thing only, which picture would let them reach the answer themselves? Say what must be compared or followed, then draw exactly that: the options against each other on the measures that decide between them; a value moving toward its target; where the time or money went; the mechanism, with the place it breaks; the work itself, large. When no chart block draws it, draw it yourself. A picture of numbers the answer does not rest on is decoration.
3. **Order by the reader's next question.** The answer, its picture, then what they would ask next, in that order. Leave open what they need, fold what they would only check, and delete what they would not miss.
4. **Check every number in view against its source**: the value, the period, the version or build, and how many samples. A number from another day or another build says so beside it. This is where pages that read well went wrong.
5. **Look, as the reader.** Run `viz look <page>` and open both screenshots, the wide one and the phone. Can you answer the question from the picture without the text? Is anything they must do in view before they scroll? What would you ask that is not there, and what would you not miss? Fix the worst and look again, until you would change nothing.

A few things hold on every page and stay in code: the author line and feedback box, a page that fits a phone, every number with its source and whole, and [page_split.py](../../../hooks/page_split.py)'s limits on prose and its floor for charts.
Name the page's job for that hook, as `job` in a spec or `<meta name="page-job" content="<job>">` in a hand-written page: `status`, `measure`, `pick`, `decide`, `explain`, `verify`, `show` or `research`. Only `status`, `measure` and unnamed pages owe the chart floor.
