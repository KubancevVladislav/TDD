# ПР6. Бонусная программа

Вариант 4. Кубанцев Владислав, M3402, [KubancevVladislav](https://github.com/KubancevVladislav).

Сервис начисляет 5% от суммы, оплаченной деньгами, позволяет оплатить бонусами до 30% заказа и отменяет начисление при возврате. Повтор успешного запроса с тем же `operationId` не меняет баланс.

Один бонус равен рублю. Для каждого заказа допустимы одно списание, одно начисление и одна отмена начисления. Если бонусы уже потрачены, после возврата баланс может стать отрицательным.

## Запуск

Python 3.13. Активируйте виртуальное окружение и запустите проверку из корня проекта.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
```

Тесты сами запускают серверы. Для ручной проверки откройте два терминала. В первом выполните `python -m demo_orders` (заглушка Order Service, порт 5001), во втором `python -m bonus` (API, порт 5000). База `bonus.sqlite` создаётся при запуске.

| Уровень | Команда запуска | Что проверяем |
|---|---|---|
| Unit | `python -m pytest -q tests/test_unit.py` | Округление и лимиты списания |
| API | `python -m pytest -q tests/test_api.py` | Ответы Flask и баланс в SQLite с заглушкой клиента заказов |
| Contract | `python -m pytest -q tests/test_contract.py` | Запрос к Order Service, поля ответа и ошибки |
| System | `python -m pytest -q tests/test_system.py` | Операции по HTTP, повторы, восстановление после сбоя и перезапуска |

## История TDD

1. [Расчёт бонусов и лимиты](https://github.com/KubancevVladislav/TDD/pull/1). [Red](https://github.com/KubancevVladislav/TDD/commit/1845c1e4001adde52a2549f0f2bbbf0a736924f6) → [Green](https://github.com/KubancevVladislav/TDD/commit/9797d200954361f72a569b6197d8a0b4e71f0ce5) → [Refactor](https://github.com/KubancevVladislav/TDD/commit/27217ce4bd6f275e5b534b669e135cb8fd848069)
2. [Баланс и защита от повторов](https://github.com/KubancevVladislav/TDD/pull/2). [Red](https://github.com/KubancevVladislav/TDD/commit/6efd7ea97944b0c43bd791725de7ff520ba5aa77) → [Green](https://github.com/KubancevVladislav/TDD/commit/242f7e056e205fce53a0ad8ea4de810449fd66aa) → [Refactor](https://github.com/KubancevVladislav/TDD/commit/f8f22d2913f8a1424e3cad7a546feee3ed226590)
3. [Контракт заказов и сквозные тесты](https://github.com/KubancevVladislav/TDD/pull/3). [Red](https://github.com/KubancevVladislav/TDD/commit/1714723f3727cbd74a4352c30d25d4d9d1c71931) → [Green](https://github.com/KubancevVladislav/TDD/commit/ecec8996e344931ea046752991554c791cf7c7f9) → [Refactor](https://github.com/KubancevVladislav/TDD/commit/3b30f3502b5e245d9517598009698eab5056c4ba)

[PR №4](https://github.com/KubancevVladislav/TDD/pull/4) добавляет README, [PR №5](https://github.com/KubancevVladislav/TDD/pull/5) уточняет команды и приводит окончания строк к LF.

Итоговый коммит с кодом и тестами [`d87880285ecc0978064d6956c04125b389218a8c`](https://github.com/KubancevVladislav/TDD/commit/d87880285ecc0978064d6956c04125b389218a8c). [GitHub Actions](.github/workflows/tests.yml) запускает весь набор на каждом PR в main. [Успешный запуск](https://github.com/KubancevVladislav/TDD/actions/runs/50223066385).
