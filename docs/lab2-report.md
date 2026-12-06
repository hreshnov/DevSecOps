# Лабораторна робота №2. Секрети під замком

**Студент:** Грешнов Владислав Денисович, КН-26м. **Варіант:** 5.  
**Дисципліна:** DevSecOps та забезпечення якості програмних продуктів.  
**Дата:** 06.12.2026. [Основний репозиторій](https://github.com/hreshnov/DevSecOps),
[приватний полігон](https://github.com/hreshnov/DevSecOps-leak-drill).
**Pull request:** [#6](https://github.com/hreshnov/DevSecOps/pull/6), squash merge виконано.
Доступ викладача: [фактичний стан](delivery-status.md).

## Конфігурація й три рубежі

Майстер-код має префікс `ESC-` і три групи по чотири цифри через дефіс.
Він читається тільки зі змінної середовища; `.env` ігнорується, у
`.env.example` немає робочого значення. `repr(Settings)` приховує код,
помилки конфігурації не повторюють введене значення. Поведінка перевірена
в [test_config.py](../tests/test_config.py).

Перший рубіж — не зберігати секрет у коді. Другий — локальні хуки до
коміту. Третій — серверне сканування та CI. Хук можна обійти; сканер не
розуміє кожного довільного формату; приватний репозиторій також клонують.
Тому один засіб не замінює решту.

Повна конфігурація Gitleaks — [.gitleaks.toml](../.gitleaks.toml):

```toml
title = "Escape Lab secret detection"
[extend]
useDefault = true

[[rules]]
id = "escape-master-code"
description = "Master code: ESC followed by three groups of four digits"
regex = '''(?:^|[^A-Za-z0-9-])(ESC-[0-9]{4}-[0-9]{4}-[0-9]{4})(?:$|[^A-Za-z0-9-])'''
secretGroup = 1
keywords = ["ESC-"]

# These exact published values are content hashes / a public key fingerprint.
[[allowlists]]
description = "Exact public evidence digests; no credential values"
regexTarget = "secret"
regexes = [
  '''^f2813acbd48144051ce634d9342f86908c607c8396b4f8e0ad77784b63df8517$''',
  '''^5ae122f5f20d3d942272fd12cba03afbf5e37fc5e9fd9edec0503a1226779afb$''',
  '''^FOIVgf/TZD5kN3OCOac8lDOU5JDjCkFOCHgZZTdGAl0$''',
]

```

Зовнішні групи задають межі й відкидають частину довшого ідентифікатора;
перша захоплювальна група містить саме секрет. `[0-9]{4}` — рівно чотири
цифри. Збережені стандартні правила Gitleaks. Висока ентропія не потрібна:
це структурований цифровий код, а не випадковий довгий API-токен.

Повна [.pre-commit-config.yaml](../.pre-commit-config.yaml):

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.1
    hooks:
      - id: gitleaks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: detect-private-key
      - id: check-added-large-files
        args: [--maxkb=1024]
      - id: check-merge-conflict
```

Ліміт великих файлів — 1 MiB: він дозволяє повні реальні скриншоти
налаштувань, зберігаючи блокування великих артефактів і випадкових архівів.

## Реальні перевірки хуків

Перевірки виконані в окремому локальному клоні, щоб не забруднювати
основну історію. Обидві спроби `git commit` повернули код 1; HEAD не змінився.

| Спроба | Результат | Протокол |
|---|---|---|
| Вигаданий код у текстовому файлі | Gitleaks Failed, 1 знахідка | [master_code.log](evidence/hooks/master_code.log) |
| Фіктивний заголовок приватного ключа, без реального ключа | detect-private-key Failed | [private_key_header.log](evidence/hooks/private_key_header.log) |
| Нефункціональна фікстура конфігурації | Gitleaks Passed | [narrow_fixture_allow.log](evidence/hooks/narrow_fixture_allow.log) |

Для хибного спрацювання використано **однорядковий `gitleaks:allow`** біля
явно тестового коду з нулів у `tests/test_config.py`. Це не глобальна
allowlist і не виключення всього каталогу tests. Інший код на іншому рядку
і далі блокується. Окремі точні SHA-256 вихідних файлів і відбиток публічного
Signing Key дали хибні спрацювання generic-api-key у протоколах. Для них
додані лише три повністю закріплені значення у `[[allowlists]]`; каталоги
доказів не виключені зі сканування. Машинні підсумки — [results.json](evidence/hooks/results.json).

## Полігон та очищення

Створено три підписані коміти: README → конфігурація з вигаданим кодом →
видалення конфігурації. Після видалення `gitleaks dir` знайшов 0, а
`gitleaks git` — 1. Зміна останнього дерева не вилучає попередні об'єкти Git.

Код ротовано в локальному ігнорованому `.env`. У незалежному клоні виконано
filter-repo; після очищення Gitleaks повернув 0 знахідок. Реальні журнали:
[до](evidence/secrets/gitleaks_history.log),
[після](evidence/secrets/gitleaks_after.log),
[фільтрація](evidence/secrets/filter_repo.log),
[commit-map](evidence/secrets/commit-map.txt).
Два порожні коміти вилучені; початковий отримав новий хеш, старий підпис
знято. Повний розбір і план реагування — [INCIDENT-001.md](../INCIDENT-001.md).
Віддалений полігон також перевірено: початкові три коміти опубліковані,
потім виконаний force-with-lease тільки для цього приватного репозиторію.
Свіжий клон GitHub містить один очищений коміт `b9db2f9`; Gitleaks — 0.
[Протокол оновлення](evidence/remote/leak_remote_cleanup.log),
[сканування свіжого клону](evidence/remote/leak_remote_scan.log),
[машинний підсумок](evidence/remote/leak_remote_summary.json).

![Три підписані коміти до очищення](evidence/github/leak-before.jpg)

## Додаткове завдання: Gitleaks і TruffleHog до очищення

Обидва сканери перевіряли ту саму неочищену історію. Версії:
Gitleaks 8.30.1, TruffleHog 3.100.1. Час — повний wall-clock окремої команди
на цьому Mac, без усереднення кількох запусків.

| Перевірка | Знахідки | Час, с | Код завершення |
|---|---:|---:|---:|
| Gitleaks, поточний каталог, власне правило | 0 | 1.212 | 0 |
| Gitleaks, Git-історія, власне правило | 1 | 1.214 | 1 |
| TruffleHog, стандартні детектори | 0 | 4.785 | 0 |
| TruffleHog, доданий власний regex | 1 | 3.000 | 183 |

Стандартні детектори TruffleHog не знають нашого внутрішнього формату.
Додано [.trufflehog.yaml](../.trufflehog.yaml), перевірка зовнішнім сервісом
вимкнена (`--no-verification --no-update`). Знахідка **unverified** означає
збіг формату, а не чинний доступ до дверей. Не надсилали вигаданий код
жодному зовнішньому сервісу перевірки. Висновок про швидкість обмежений
малим полігоном; ці числа не доводять перевагу сканера на великих історіях.
Докази: [таблиця JSON](evidence/secrets/scanner_comparison.json),
[TruffleHog зі значенням прихованим](evidence/secrets/trufflehog_redacted.json).

## GitHub Security

Увімкнені приватні повідомлення про вразливості, Dependency graph,
Dependabot alerts і security updates. Файл Dependabot налаштований щотижня
для pip і GitHub Actions. Secret Protection і Push protection увімкнені;
їхні стандартні формати не замінюють наше правило майстер-коду.

![Private reports, dependency graph і alerts](evidence/github/security-dependencies.jpg)
![Security updates](evidence/github/dependabot.jpg)
![Secret Protection і Push protection](evidence/github/push-protection.jpg)

## Контрольні питання і висновок

**Чому видалення файлу не допомагає?** Старі коміти містять старий blob;
його можна прочитати без поточного файлу. Потрібні ротація і, за потреби,
узгоджене очищення історії.

**Чому pre-commit не гарантія?** Це локальна програма: її можуть не
встановити або пропустити. Її доповнюють CI і серверні засоби захисту.

**Що відбувається з підписами після filter-repo?** Новий вміст або батько
змінює хеш. Старий підпис стосувався іншого коміту; інструмент його знімає.

Перевірено, що environment, хуки та сканування історії закривають різні
шляхи витоку. Першою дією реального реагування лишається відкликання коду,
бо видалення Git-об'єктів не припиняє використання вже скопійованого секрету.

Джерела: [Gitleaks](https://github.com/gitleaks/gitleaks),
[TruffleHog custom detectors](https://github.com/trufflesecurity/trufflehog#custom-regex-detectors),
[git-filter-repo](https://github.com/newren/git-filter-repo),
[pre-commit](https://pre-commit.com/).
