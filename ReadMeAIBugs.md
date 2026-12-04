# ReadMeAIBugs

## בעיות שזוהו

1. יש ייבוא גם לספרייה של `Playwright` וגם ל-`Selenium`, זה ערבוב של שתי ספריות שעושות אותו הדבר אבל בשיטות שונות לחלוטין, יש למחוק אחת מהן, ומכיוון שלא נעשה כל שימוש ב-`Selenium`, יש למחוק אותה.
2. יש שימוש ב-`time.sleep()`, זוהי המתנה קבועה וסטטית, שימוש בהמתנות הוא לעיתים קרובות הכרחי אבל המתנות מסוג כזה הן לרוב ארוכות יותר מהנחוץ (ובמקרים מסוימים דווקא קצרות מדי), זה הופך את הטסט ל-`Flaky`.
   במקרה זה עדיף להישען על המתנות דינמיות שקיימות ב-`Playwright` (וגם ב-`Selenium`), לדוגמה באמצעות:
   ```python
   locator.wait_for(state="<SOME_STATE>")
   ```
   או
   ```python
   expect(page.locator("<SOME_SELECTOR>")).to_be_<SOME_STATE>()
   ```
   לאחר התיקון הזה, כדאי להוריד גם את הייבוא לספריית `time` שכבר לא תהיה בשימוש
3. אין שום `assertions`, השורה שלפני האחרונה רק מבצעת השמה של `locator` לתוך המשתנה `results`, לא מתבצעת שום בדיקה.
   נראה שהבדיקה שאמורה להיות היא הימצאות של תוצאות חיפוש, במקרה זה הקוד אמור להיות:
   ```python
   expect(page.locator(".result-item").first).to_be_visible()
   ```
   יש לציין שבמקרה זה יהיה צורך בייבוא נוסף:
   ```python
   from playwright.sync_api import expect
   ```
   או יותר נכון פשוט לתקן את הייבוא הקיים:
   ```python
   from playwright.sync_api import sync_playwright, expect
   ```
4. שימוש ב-`selector` כללי מדי, `.button` יתאים לכל כפתור שיכול להיות בעמוד, `Playwright` עובד במצב `strict` כברירת מחדל ויזרוק במצה הזה שגיאה.
   יש לחפש לפי `selector` יותר ספציפי, כמו `id`:
   ```python
   page.locator("#search-button").click()
   ```
