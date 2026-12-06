# Лабораторна робота №1. Безпечний репозиторій

**Дисципліна:** DevSecOps та забезпечення якості програмних продуктів.  
**Студент:** Грешнов Владислав Денисович, КН-26м.  
**Варіант:** 5. **Дата:** 06.12.2026.  
**Репозиторій:** [hreshnov/DevSecOps](https://github.com/hreshnov/DevSecOps).

## Мета і легенда

Підготувати основу квесту «Втеча з лабораторії»: кімнати, таймер, підказки,
рекорди. У роботах 3–4 реалізований модуль рахунку та його API; бронювання
ще не реалізоване. Захищаємо джерело коду й шлях змін до головної гілки.

## Виконані кроки й докази

Створено Public-репозиторій, README, MIT LICENSE, SECURITY.md, .gitignore,
CODEOWNERS і шаблон PR. `.env`, приватні ключі, локальні середовища й
результати мутацій не повинні потрапляти до Git. CODEOWNERS вказує
реального власника `@hreshnov`; це відповідальність за файли, а не
незалежна перевірка власного PR.

Обрано **Trunk-based**: одна довгоживуча `main`, короткі гілки
`short/<issue>-<опис>`, життя гілки до одного дня. Scope комітів — `rooms`.
Правила описані у [branching.md](branching.md).

SSH-підписування налаштоване локально для цього репозиторію; глобальні
Git/SSH-налаштування комп'ютера не змінюються. Ключ підпису відокремлений
від транспортних ключів доступу. Відбиток Signing Key:
`SHA256:FOIVgf/TZD5kN3OCOac8lDOU5JDjCkFOCHgZZTdGAl0`.
Локальна перевірка трьох комітів полігону наведена в
[history_before.log](evidence/secrets/history_before.log).

Vigilant mode увімкнений:

![Vigilant mode](evidence/github/vigilant-mode.jpg)

Під час перевірки 2FA була вимкнена. Власник має сам налаштувати застосунок
автентифікації та зберегти коди відновлення. Поки цього немає, вимога 2FA
не виконана. Незалежний рецензент не залучався за умовою індивідуальної
роботи; не заявляються approval чи Code Owner review від іншої людини.

**PR ЛР1:** [#5](https://github.com/hreshnov/DevSecOps/pull/5). Два робочі
SSH-підписані коміти інтегровані squash-комітом `010df90`.
Вікно GitHub Verified показує саме SSH Key Fingerprint:

![SSH Verified](evidence/github/ssh-verified.jpg)

Збережені правила `main` підтверджені UI та негативними експериментами:

![PR та індивідуальний режим](evidence/github/branch-protection-top.jpg)
![Обов’язковий CI quality](evidence/github/branch-protection-ci.jpg)
![Підписи, лінійність і заборона обходу](evidence/github/branch-protection-bottom.jpg)

| Перевірка | Реальний результат |
|---|---|
| Прямий signed push | GH006, Changes must be made through a pull request |
| Прямий unsigned push | GH006, Commits must have verified signatures; додатково потрібен PR |
| Непідписаний PR | [#9](https://github.com/hreshnov/DevSecOps/pull/9): Merging is blocked; Commits must have verified signatures |

Протоколи [signed_direct.log](evidence/remote/signed_direct.log) і
[unsigned_direct.log](evidence/remote/unsigned_direct.log) мають код
завершення 1. Контрольний PR закритий **без злиття**; перевірочний файл
не потрапив у main.

![Блокування непідписаного PR](evidence/github/unsigned-pr-blocked.jpg)

## Додаткове завдання: Require linear history

Використаний спосіб інтеграції — **squash merge**. PR може містити декілька
SSH-підписаних робочих комітів; у `main` з'являється один новий коміт з одним
батьком. Звичайний merge створив би вузол із двома батьками й порушив би
лінійну історію. Rebase також може зберегти лінію, але змінює хеші робочих
комітів. Squash-коміт, створений GitHub, підписується ключем GitHub;
це не SSH-підпис первинних локальних комітів.

Налаштований захист `main`: PR, `quality` від GitHub Actions, актуальність
гілки перед злиттям, розв'язані обговорення, підписи, лінійна
історія, заборона force push і видалення, застосування до адміністраторів.
В індивідуальному режимі кількість обов'язкових approvals — 0. Для команди
потрібно додати реального рецензента й увімкнути один approval,
Dismiss stale approvals та Code Owner review.

## Експеримент «Самозванець»

В окремому [публічному полігоні](https://github.com/hreshnov/DevSecOps-impostor-test)
створено підписаний початок і навмисно непідписаний
[коміт a4b8bf9](https://github.com/hreshnov/DevSecOps-impostor-test/commit/a4b8bf96512bb2f70d8a3d3302ad42b0a9f09c31).
У Git задано довільне навчальне ім’я автора, але **тільки власну** noreply-адресу.
GitHub пов’язав email із `hreshnov`, а Vigilant mode показав **Unverified**.
Це демонстрація недостовірності текстового поля автора, не імітація іншої
реальної людини. [Локальні дані](evidence/identity/summary.json) підтверджують
відсутність підпису (`N`). Підпис пов’язує вміст із ключем; серверне правило
додатково заборонило інтеграцію такого коміту у головному репозиторії.

![Власна атрибуція без підпису](evidence/github/impostor-unverified.jpg)

[Історія main](evidence/remote/main-linear-history.log) після чотирьох PR
містить п’ять вузлів, у кожного не більш як один батько. PR #8 містив
підписаний merge-коміт для розв’язання конфліктів у робочій гілці; squash
не переніс його як merge-вузол у main.

## Три контрольні питання

**Чому автор у Git не доводить авторство?** Поля автора — текстові дані,
які може задати кожен. Підпис перевіряє ключ і незмінність підписаного
вмісту, а GitHub пов'язує ключ із обліковим записом.

**SSH чи GPG?** Обидва способи підписують вміст коміту. У SSH використано
Ed25519 і механізм allowed signers; GPG має власну модель ключів та довіри.
Транспортний SSH-доступ і SSH-підпис — незалежні функції.

**Що захищає linear history?** Він не допускає merge-комітів і спрощує
аудит, bisect і повернення змін. Він не перевіряє правильність коду та
не замінює тести, рецензію чи захист облікового запису.

## Висновок

Підготовлено ізольовану ідентичність і правила роботи з історією.
Підписи протидіють непомітній підміні авторства, PR і CI перевіряють зміни,
захист гілки обмежує пряме втручання. Відкриті питання — особиста 2FA,
незалежний review. Віддалені перевірки push, PR і власної атрибуції виконані.

Джерела: [GitHub: signed commits](https://docs.github.com/en/authentication/managing-commit-signature-verification/about-commit-signature-verification),
[protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches),
[Vigilant mode](https://docs.github.com/en/authentication/managing-commit-signature-verification/displaying-verification-statuses-for-all-of-your-commits).
