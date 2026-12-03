# Интерпретатор упрощённого Pascal

Чистый Python, только стандартная библиотека, без генераторов парсеров и без `eval`/`exec`/`ast.literal_eval`.
Три этапа: лексический анализ -> рекурсивный спуск -> вычисление по AST с областями видимости.

## Запуск

```bash
python pascal/main.py path/to/program.pas   # из корня репозитория
python main.py path/to/program.pas          # обёртка в корне
cd pascal && python main.py program.pas     # из каталога pascal
```

Успех -> код `0`, в stdout одна строка JSON с отсортированными ключами:

```
$ python pascal/main.py program.pas
{"x": 17, "y": 11.0}
```

Ошибка -> код `1`, пустой stdout и одна строка в stderr формата
`<файл>:<строка>:<столбец>: <категория>: <сообщение>`:

```
input.txt:2:10: runtime: undefined variable 'y'
input.txt:2:12: runtime: division by zero
input.txt:3:5: syntax: expected ';'
input.txt:1:14: lexical: unexpected character '@'
```

Позиция - начало токена; при преждевременном конце файла - последняя строка и столбец за её последним символом.
Если файл не найден/нечитаем - сообщение в stderr и код `1`.

## Структура

```
main.py           обёртка для запуска из корня
pascal/main.py    точка входа
pascal/cli.py     аргументы, чтение файла, JSON в stdout, ошибки в stderr
pascal/token.py   TokenType, Token (значение + строка + столбец)
pascal/lexer.py   текст -> токены
pascal/nodes.py   AST: Program, Block, Assign, Var, Number, BinOp, UnaryOp, Empty
pascal/parser.py  рекурсивный спуск по грамматике
pascal/interpreter.py  NodeVisitor + Interpreter со стеком областей видимости
pascal/errors.py  lexical / syntax / runtime + позиция
tests/test_pascal.py
```

## Грамматика

```
program           ::= complex_statement DOT
complex_statement ::= BEGIN statement_list END
statement_list    ::= statement { SEMI statement }
statement         ::= complex_statement | assignment | empty
assignment        ::= variable ASSIGN expr
variable          ::= ID
empty             ::= ''
expr              ::= term { ( '+' | '-' ) term }
term              ::= factor { ( '*' | '/' ) factor }
factor            ::= ( '+' | '-' ) factor | NUMBER | LPAREN expr RPAREN | variable
```

`{ X }` - ноль или более повторений: `expr`/`term` реализованы циклами (левая ассоциативность).

## Лексика и семантика

* `BEGIN`/`END` без учёта регистра; идентификаторы регистрозависимы (`x` ≠ `X`).
* `ID` - буква или `_`, далее буквы, цифры, `_` (ASCII).
* `NUMBER` - `digit { digit } [ '.' digit { digit } ]`: `.5` -> `DOT NUMBER(5)`, `5.` -> `NUMBER(5) DOT`; `1e3` не поддерживается.
* `:=` неделимо: `:` без `=` - лексическая ошибка. Деление - `/` (в таблице токенов `\` - опечатка).
* Литерал без дробной части - int, иначе float; `+ - *` и унарные дают int только при целых операндах.
* `/` всегда вещественное (`2 / 2 = 1.0`); деление на `0`/`0.0`/`-0.0` - runtime-ошибка на токене `/`.
* Каждый `BEGIN ... END` - новая область видимости, блок программы - корневая; чтение и запись ищут имя наружу,
  присваивание создаёт переменную только если имени нет нигде (без затенения); выводится только корневая область.

## Тесты и покрытие

```bash
uv sync
uv run pytest --cov=pascal --cov-report=term-missing
# без uv:
python -m pytest --cov=pascal --cov-report=term-missing
coverage run -m pytest && coverage report -m
```

16 тестов: примеры из задания, арифметика и типы, области видимости, пустые операторы,
лексические / синтаксические / runtime-ошибки, вывод CLI и чтение файлов. Покрытие - 100%.