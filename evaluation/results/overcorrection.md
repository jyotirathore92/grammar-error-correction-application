# Overcorrection on the practice sentences

Our app uses -1.0, and -1.5 with LanguageTool's support.

| Cut-off | Correct sentences changed | Right | Wrong | Precision | Recall | F0.5 |
|---|---|---|---|---|---|---|
| No gate | 6 of 100 | 424 | 63 | 87.1% | 78.7% | 0.852 |
| -4.0 | 3 of 100 | 414 | 41 | 91.0% | 77.4% | 0.879 |
| -2.0 | 2 of 100 | 411 | 37 | 91.7% | 77.3% | 0.884 |
| -1.0 | 2 of 100 | 408 | 35 | 92.1% | 77.1% | 0.887 |
| 0.0 | 1 of 100 | 391 | 32 | 92.4% | 74.2% | 0.881 |
| 1.0 | 0 of 100 | 346 | 23 | 93.8% | 68.8% | 0.874 |
| 2.0 | 0 of 100 | 288 | 17 | 94.4% | 60.4% | 0.849 |
| 3.0 | 0 of 100 | 217 | 10 | 95.6% | 48.3% | 0.800 |
| 4.0 | 0 of 100 | 161 | 8 | 95.3% | 37.2% | 0.726 |

## Changes suggested for correct sentences

| Correct sentence | Suggested change | Score | Gate |
|---|---|---|---|
| Our group decided to open Waseda Cafe. | Waseda → Waseca | -14.21 | Rejected |
| They might be bored of reading a complex passage. | of → with | -3.87 | Rejected |
| When there is need to do something, young people do not think. | (nothing) → a | -0.11 | Accepted |
| Second, Menzied points out that Chinese ships in the 1400s used very distinctive anchors that were round stones with a hole in the middle. | Menzied → Menzies | -10.40 | Rejected |
| Also, the lecture mentioned that the stone placed between the Sphinx's front paws was not placed there during the time of the old kingdom's king, Khafre. | Khafre → Hare | -12.49 | Rejected |
| Thus I see more people opting for their own car in the near future. | car → cars | 0.27 | Accepted |
