# Як запустити проєкт

Ця інструкція починається **в корені репозиторію DevSecOps** — там, де
лежать `README.md`, `requirements-dev.txt` і каталог `src`.
Розташування папки на комп'ютері довільне. Docker не потрібний.

## 1. Отримати файли

На GitHub натисніть **Code → Download ZIP**, розпакуйте архів і відкрийте
термінал у розпакованій папці. Або виконайте:

```sh
git clone https://github.com/hreshnov/DevSecOps.git
cd DevSecOps
```

Для звичайного запуску достатньо [Python 3.12](https://www.python.org/downloads/). Git потрібний для клонування,
історії та хуків. Для мутаційних тестів у Windows використовуйте WSL.

## 2. Створити локальне середовище

macOS / Linux / WSL:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Windows PowerShell (API і pytest):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

## 3. Задати вигаданий майстер-код

Скопіюйте `.env.example` у `.env` (`cp .env.example .env`, у PowerShell —
`Copy-Item .env.example .env`). Відкрийте `.env` у редакторі та заповніть
`ESCAPE_MASTER_CODE`: префікс `ESC-` і три групи по чотири цифри через дефіс.
Вигадайте цифри самостійно; навчальний код не має відкривати реальні двері.
Файл `.env` ігнорується Git. Не вставляйте його в звіт чи чат.

API читає **змінні середовища**, а uvicorn завантажує їх із `.env` через
параметр `--env-file`. Сам модуль конфігурації файли не читає.

## 4. Запустити API

```sh
python -m uvicorn escape_lab.api:create_app --factory --app-dir src --env-file .env --host 127.0.0.1 --port 8000
```

Відкрийте <http://127.0.0.1:8000/docs>. У `POST /games/score` натисніть
**Try it out**, вставте приклад і натисніть **Execute**:

```json
{
  "team_id": "team-a",
  "started_at": "2026-12-01T12:00:00Z",
  "finished_at": "2026-12-01T12:10:00Z",
  "hints": 2
}
```

Рахунок — `2880`, допуск до рекорду — `true`. Перший запис оновлює рекорд;
повторення рівного рахунку повертає `record_updated: false`.
`GET /health` повертає `{"status":"ok"}`. Зупинка — **Ctrl+C** у терміналі.

Таблиця рекордів зберігається в пам'яті одного процесу й очищається після
перезапуску. Це навчальний API розрахунку, а не готова система бронювання.
Дати задає клієнт для відтворюваного експерименту; у реальному квесті
час завершення й право запису рекорду має підтверджувати сервер.

## 5. Запустити тести

У другому терміналі відкрийте ту саму папку та активуйте `.venv`:

```sh
python -m pytest -v --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=90
python scripts/manual_mutants.py
mutmut run
mutmut results
```

Змінна з майстер-кодом для pytest не потрібна: тести ізольовано підставляють
явно нефункціональну фікстуру. Ручні мутації працюють у тимчасових копіях.
`mutmut` створює ігнорований каталог `mutants/`; порожній `mutmut results`
означає, що немає вцілілих чи інших проблемних мутантів.

## 6. Перевірити секрети до коміту

У клонованому Git-репозиторії:

```sh
pre-commit install
pre-commit run --all-files
```

Перший запуск потребує інтернету і Go для складання офіційного Gitleaks hook.
Встановлення Go: <https://go.dev/doc/install>.
Окремі сканери можна встановити з офіційних джерел:
[Gitleaks](https://github.com/gitleaks/gitleaks/releases),
[TruffleHog](https://github.com/trufflesecurity/trufflehog/releases).

```sh
gitleaks dir . --config .gitleaks.toml --redact=100
gitleaks git . --config .gitleaks.toml --redact=100
```

Перша команда перевіряє поточні файли, друга — історію. Локальний `.env`
із майстер-кодом може бути знайдений перевіркою каталогу — це очікуване
спрацювання. `.gitignore` захищає від додавання файла до Git, а не від
його читання сканером. Для перевірки пакета здачі скануйте чисту копію без `.env`. Для ZIP без `.git`
доступна лише перевірка каталогу. Полігон очищення історії окремий від
основного репозиторію; не запускайте `filter-repo` чи force push у цьому проєкті.

## 7. Навантажувальні експерименти

Установіть [k6 з офіційного джерела](https://grafana.com/docs/k6/latest/set-up/install-k6/).
Для API, запущеного на порту 8000:

```sh
k6 run perf/load.js
k6 run perf/stress.js
```

Це лише локальні запити. `load.js` утримує 100 VU одну хвилину.
`stress.js` піднімається до 1200 VU й навмисно може завершитися кодом **99**:
це порушений поріг, а не помилка встановлення. Перед стрес-тестом закрийте
важкі програми. Пороги для 200 і очікуваних 400 розділено тегами.

Повний відтворюваний протокол із чотирма прогонами, окремим API на порту
8015, CPU/RSS та JSON-результатами:

macOS / Linux / WSL:

```sh
set -a
source .env
set +a
python scripts/performance.py --output .runtime/performance-new
```

Скрипт не перезаписує наявні результати й сам зупиняє створені ним процеси.
Готові вимірювання здачі лежать у `docs/evidence/performance/`.
Імітація затримки керується `AUDIT_MODE=blocking|async` і
`AUDIT_DELAY_MS=0..1000`; звичайний запуск має `async` і `0`.

## Типові проблеми

| Симптом | Дія |
|---|---|
| `No module named ...` | Активуйте `.venv` і встановіть `requirements-dev.txt`. |
| `ESCAPE_MASTER_CODE обов'язкова` | Заповніть `.env` і передайте `--env-file .env`. |
| `Address already in use` | Зупиніть попередній API або виберіть інший `--port`; для k6 задайте `BASE_URL`. |
| 422 у відповіді | Перевірте цілі невід'ємні hints, часовий пояс у датах, латиницю/цифри/`_-` у team_id. |
| 400 у відповіді | Час завершення раніший за початок. |
| Тест мутацій не стартує у Windows | Запустіть його в WSL. |
| Після перезапуску зник рекорд | Сховище навчальне, у пам'яті процесу. |

SSH-ключі автора, робочі віртуальні середовища й сторонні каталоги з його
комп'ютера для запуску не потрібні.
