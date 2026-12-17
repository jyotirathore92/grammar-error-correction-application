# What happened to each failed sentence

## 2. SHE PULL OUT OF RACE.

- Expected: SHE PULLED OUT OF THE RACE. || SHE PULLS OUT OF THE RACE.
- Our app: SHE PULLS OUT OF RACE.
- Raw T5: SHE PULLS OUT OF RACE.
- T5 suggests: She pulls out of race.
  - `pull` → `pulls`, Subject-verb agreement
- LanguageTool: `pull` → pulls, pulled
- Gate: `pull` → `pulls` scores 0.62 with support, accepted

## 3. I'll meat you.

- Expected: I'll meet you.
- Our app: I'll meat you.
- Raw T5: I'll meat you.
- T5 suggests: I'll meat you.
- LanguageTool: `meat` → beat, eat, heat, mean, meet
- Gate: nothing to decide

## 8. She went to office.

- Expected: She went to the office.
- Our app: She went to office.
- Raw T5: She went to office.
- T5 suggests: She went to office.
- LanguageTool: nothing
- Gate: nothing to decide

## 12. ICICI Bank revise FD interest rate.

- Expected: ICICI Bank revises FD interest rates. || ICICI Bank revised FD interest rates.
- Our app: ICICI Bank revise FD interest rate.
- Raw T5: ICICI Bank revise FD interest rate.
- T5 suggests: ICICI Bank revise FD interest rate.
- LanguageTool: nothing
- Gate: nothing to decide

## 13. Tomorrow is childrens' day.

- Expected: Tomorrow is children's day. || Tomorrow is Children's Day.
- Our app: Tomorrow is childrens' day.
- Raw T5: Tomorrow is children's day.
- T5 suggests: Tomorrow is children's day.
  - `childrens'` → `children's`, Other
- LanguageTool: `childrens` → children's, children
- Gate: `childrens` → `children` scores -3.37 with support, rejected

## 14. It is my birthday yesterday.

- Expected: It was my birthday yesterday.
- Our app: It is my birthday yesterday.
- Raw T5: It is my birthday yesterday.
- T5 suggests: It is my birthday yesterday.
- LanguageTool: nothing
- Gate: nothing to decide

## 17. I loves travelling.

- Expected: I love travelling.
- Our app: I loves travelling.
- Raw T5: I love travelling.
- T5 suggests: I love travelling.
  - `loves` → `love`, Other
- LanguageTool: `loves` → love
- Gate: nothing to decide

## 20. My fav colour is blue.

- Expected: My fav colour is blue.
- Our app: My fav colour is blue.
- Raw T5: My favorite colour is blue.
- T5 suggests: My favorite colour is blue.
  - `fav` → `favorite`, Other
- LanguageTool: `colour` → color
- Gate: nothing to decide

## 21. My kids toys are everywhere.

- Expected: My kids' toys are everywhere. || My kid's toys are everywhere.
- Our app: My kids toys are everywhere.
- Raw T5: My kids toys are everywhere.
- T5 suggests: My kids toys are everywhere.
- LanguageTool: nothing
- Gate: nothing to decide

## 23. I like rains.

- Expected: I like the rain. || I like rain.
- Our app: I like rains.
- Raw T5: I like rains.
- T5 suggests: I like rains.
- LanguageTool: nothing
- Gate: nothing to decide

## 28. She was laying on the floors.

- Expected: She was lying on the floor.
- Our app: She was laying on the floors.
- Raw T5: She was laying on the floors.
- T5 suggests: She was laying on the floors.
- LanguageTool: nothing
- Gate: nothing to decide

## 29. Lets go for a walk.

- Expected: Let's go for a walk.
- Our app: Lets go for a walk.
- Raw T5: Let's go for a walk.
- T5 suggests: Let's go for a walk.
  - `Lets` → `Let's`, Other
- LanguageTool: `Lets` → Let's
- Gate: nothing to decide

## 33. Which clothes is this?

- Expected: Which clothes are these?
- Our app: Which clothes is this?
- Raw T5: Which clothes is this?
- T5 suggests: Which clothes is this?
- LanguageTool: nothing
- Gate: nothing to decide

## 36. I am scared of height.

- Expected: I am scared of heights.
- Our app: I am scared of height.
- Raw T5: I am scared of height.
- T5 suggests: I am scared of height.
- LanguageTool: nothing
- Gate: nothing to decide

## 38. Some friendship lasts longer.

- Expected: Some friendships last longer.
- Our app: Some friendship lasts longer.
- Raw T5: Some friendship lasts longer.
- T5 suggests: Some friendship lasts longer.
- LanguageTool: nothing
- Gate: nothing to decide

## 41. Its very cold outside.

- Expected: It's very cold outside. || It is very cold outside.
- Our app: Its very cold outside.
- Raw T5: It is very cold outside.
- T5 suggests: It is very cold outside.
  - `Its` → `It`, Pronoun agreement
  - `(nothing)` → `is`, Other
- LanguageTool: nothing
- Gate: `Its` → `It` scores -6.60, rejected

## 43. I busy.

- Expected: I am busy. || I'm busy.
- Our app: I busy.
- Raw T5: I am busy.
- T5 suggests: I am busy.
  - `(nothing)` → `am`, Other
- LanguageTool: nothing
- Gate: nothing to decide

## 45. Him will eat later.

- Expected: He will eat later.
- Our app: Him will eat later.
- Raw T5: Him will eat later.
- T5 suggests: Him will eat later.
- LanguageTool: nothing
- Gate: nothing to decide

## 46. Sarah forgot his laptop at home before leaving for work.

- Expected: Sarah forgot her laptop at home before leaving for work.
- Our app: Sarah forgot his laptop at home before leaving for work.
- Raw T5: Sarah forgot his laptop at home before leaving for work.
- T5 suggests: Sarah forgot his laptop at home before leaving for work.
- LanguageTool: nothing
- Gate: nothing to decide

## 47. John and David prepared the slides herself.

- Expected: John and David prepared the slides themselves.
- Our app: John and David prepared the slides herself.
- Raw T5: John and David prepared the slides herself.
- T5 suggests: John and David prepared the slides herself.
- LanguageTool: nothing
- Gate: nothing to decide

## 48. Everyone should bring their own laptop, shouldn't he?

- Expected: Everyone should bring their own laptop, shouldn't they?
- Our app: Everyone should bring their own laptop, shouldn't he?
- Raw T5: Everyone should bring their own laptop, shouldn't he?
- T5 suggests: Everyone should bring their own laptop, shouldn't he?
- LanguageTool: nothing
- Gate: nothing to decide

## 49. I every morning drink coffee before starting work.

- Expected: I drink coffee every morning before starting work. || Every morning I drink coffee before starting work.
- Our app: I every morning drink coffee before starting work.
- Raw T5: I drink coffee every morning before starting work.
- T5 suggests: I drink coffee every morning before starting work.
  - `every morning drink coffee` → `drink coffee every morning`, Word order
- LanguageTool: `I` → If, I,
- Gate: `every morning drink coffee` → `drink coffee every morning` scores -6.44, rejected
- Gate: `I` → `If` scores -23.56 with support, rejected

## 50. She explained me the problem yesterday.

- Expected: She explained the problem to me yesterday.
- Our app: She explained to me the problem yesterday.
- Raw T5: She explained me the problem yesterday.
- T5 suggests: She explained me the problem yesterday.
- LanguageTool: `me` → to me
- Gate: `(nothing)` → `to` scores -0.71 with support, accepted

## 51. We discussed yesterday about the new project.

- Expected: We discussed the new project yesterday. || Yesterday we discussed the new project.
- Our app: We discussed yesterday about the new project.
- Raw T5: We discussed yesterday about the new project.
- T5 suggests: We discussed yesterday about the new project.
- LanguageTool: nothing
- Gate: nothing to decide

## 52. I will meet you on Monday at the office in 10 AM.

- Expected: I will meet you on Monday at the office at 10 AM.
- Our app: I will meet you on Monday at the office in 10 AM.
- Raw T5: I will meet you on Monday at the office in 10 AM.
- T5 suggests: I will meet you on Monday at the office in 10 AM.
- LanguageTool: nothing
- Gate: nothing to decide
