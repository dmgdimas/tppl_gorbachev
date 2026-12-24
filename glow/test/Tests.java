import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class Tests {
    private static int passed;
    private static int failed;

    public static void main(String[] args) {
        testTokens();
        testCommentsAndUnits();
        testSyntaxErrorPosition();
        testUnclosedBlock();
        testBadColor();
        testBadSymbol();
        testIndexAndBrightness();
        testWaitLimit();
        testTraceFromTask();
        testColorKeptAfterOff();
        testRepeatZero();
        testNestedRepeat();
        testTimeAccumulation();
        testAll();
        testFrameAndBrightness();
        testMainModes();
        System.out.println();
        System.out.println("Пройдено: " + passed + ", провалено: " + failed);
        if (failed > 0) {
            System.exit(1);
        }
    }

    private static void check(String name, boolean condition) {
        if (condition) {
            passed++;
            System.out.println("ok   " + name);
        } else {
            failed++;
            System.out.println("FAIL " + name);
        }
    }

    private static Ast.Program parse(String source) {
        return new Parser(new Lexer(source).tokenize()).program();
    }

    private static Interpreter run(String source) {
        Ast.Program program = parse(source);
        List<GlowException> errors = new SemanticChecker().check(program);
        if (!errors.isEmpty()) {
            throw errors.get(0);
        }
        PrintStream out = new PrintStream(new ByteArrayOutputStream(), true, StandardCharsets.UTF_8);
        Interpreter interpreter = new Interpreter(out, null);
        try {
            interpreter.run(program);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
        return interpreter;
    }

    private static String trace(String source) {
        Ast.Program program = parse(source);
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        PrintStream out = new PrintStream(bytes, true, StandardCharsets.UTF_8);
        try {
            new Interpreter(out, null).run(program);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
        return bytes.toString(StandardCharsets.UTF_8).replace("\r\n", "\n");
    }

    private static void testTokens() {
        List<Token> tokens = new Lexer("leds 2; set all color #FF0000; wait 500ms;").tokenize();
        StringBuilder types = new StringBuilder();
        for (Token token : tokens) {
            types.append(token.type).append(' ');
        }
        check("токенизация корректной программы", types.toString().equals(
                "LEDS INT SEMI SET ALL COLOR COLOR_LITERAL SEMI WAIT INT MS SEMI EOF "));
        check("позиция первого токена", tokens.get(0).line == 1 && tokens.get(0).column == 1);
    }

    private static void testCommentsAndUnits() {
        List<Token> tokens = new Lexer("// комментарий\nwait 300 ms; // ещё\nwait 1s;").tokenize();
        check("комментарии и пробел перед единицей", tokens.size() == 9
                && tokens.get(0).type == TokenType.WAIT && tokens.get(0).line == 2
                && tokens.get(1).text.equals("300") && tokens.get(2).type == TokenType.MS
                && tokens.get(6).type == TokenType.S);
    }

    private static void testSyntaxErrorPosition() {
        try {
            parse("leds 1;\non 0\noff 0;");
            check("синтаксическая ошибка без ';'", false);
        } catch (GlowException e) {
            check("синтаксическая ошибка без ';'", e.line == 3 && e.column == 1);
        }
    }

    private static void testUnclosedBlock() {
        try {
            parse("leds 1;\nrepeat 2 {\n  on 0;\n");
            check("незакрытый блок", false);
        } catch (GlowException e) {
            check("незакрытый блок", e.line == 4 && e.getMessage().contains("'}'"));
        }
    }

    private static void testBadColor() {
        try {
            new Lexer("leds 1; set 0 color #GG0000;").tokenize();
            check("неверный цвет", false);
        } catch (GlowException e) {
            check("неверный цвет", e.line == 1 && e.column == 21);
        }
        try {
            new Lexer("leds 1; set 0 color #FF00;").tokenize();
            check("короткий цвет", false);
        } catch (GlowException e) {
            check("короткий цвет", e.getMessage().contains("#RRGGBB"));
        }
    }

    private static void testBadSymbol() {
        try {
            new Lexer("leds 1;\nset 0 color @;").tokenize();
            check("недопустимый символ", false);
        } catch (GlowException e) {
            check("недопустимый символ", e.line == 2 && e.column == 13);
        }
        try {
            new Lexer("leds 1; SET 0 color #FF0000;").tokenize();
            check("ключевые слова только строчными", false);
        } catch (GlowException e) {
            check("ключевые слова только строчными", e.getMessage().contains("SET"));
        }
    }

    private static void testIndexAndBrightness() {
        List<GlowException> errors = new SemanticChecker().check(parse("leds 3;\nset 5 brightness 150%;"));
        check("две семантические ошибки", errors.size() == 2);
        check("сообщение об индексе", errors.get(0).format()
                .equals("Строка 2: индекс светодиода 5 вне диапазона 0..2"));
        check("сообщение о яркости", errors.get(1).format()
                .equals("Строка 2: яркость 150% вне диапазона 0-100%"));
    }

    private static void testWaitLimit() {
        check("предел длительности", new SemanticChecker().check(parse("leds 1; wait 61s;")).size() == 1);
        check("wait 0ms допустим", new SemanticChecker().check(parse("leds 1; wait 0ms;")).isEmpty());
    }

    private static void testTraceFromTask() {
        String expected = "0ms: LED 0 off, color #000000, brightness 100%\n"
                + "0ms: LED 0 off, color #FF0000, brightness 100%\n"
                + "0ms: LED 0 on, color #FF0000, brightness 100%\n"
                + "500ms: LED 0 off, color #FF0000, brightness 100%\n";
        check("трасса из примера", trace("leds 1;\nset 0 color #FF0000;\non 0;\nwait 500ms;\noff 0;")
                .equals(expected));
    }

    private static void testColorKeptAfterOff() {
        String trace = trace("leds 1; set 0 color #FF0000; on 0; wait 500ms; off 0; on 0;");
        check("цвет сохраняется после off", trace.contains("500ms: LED 0 off, color #FF0000, brightness 100%"));
        check("повторный on с прежним цветом", trace.contains("500ms: LED 0 on, color #FF0000, brightness 100%"));
    }

    private static void testRepeatZero() {
        Interpreter interpreter = run("leds 1; repeat 0 { on 0; wait 500ms; }");
        check("repeat 0 не исполняется", interpreter.time() == 0 && !interpreter.leds().get(0).on);
        List<GlowException> errors = new SemanticChecker()
                .check(parse("leds 1; repeat 0 { set 9 brightness 200%; }"));
        check("тело repeat 0 проверяется", errors.size() == 2);
    }

    private static void testNestedRepeat() {
        check("вложенные циклы", run("leds 1; repeat 3 { repeat 2 { wait 100ms; } }").time() == 600);
    }

    private static void testTimeAccumulation() {
        check("накопление времени", run("leds 1; wait 1s; wait 250ms; wait 0ms;").time() == 1250);
    }

    private static void testAll() {
        Interpreter interpreter = run("leds 3; set all color #00FF00; set all brightness 50%; on all;");
        boolean allOn = true;
        for (Led led : interpreter.leds()) {
            allOn = allOn && led.on && led.color().equals("#00FF00") && led.brightness == 50;
        }
        check("команды all", allOn);
        Interpreter single = run("leds 3; on 1;");
        check("одиночный индекс", !single.leds().get(0).on && single.leds().get(1).on
                && !single.leds().get(2).on);
    }

    private static void testFrameAndBrightness() {
        Interpreter red = run("leds 1; set 0 color #FF0000; on 0;");
        check("кадр из примера", red.frame().equals("F" + "FF0000" + "000000".repeat(7)));
        check("длина кадра 49", red.frame().length() == 49);
        Interpreter dim = run("leds 1; set 0 color #FFFFFF; set 0 brightness 50%; on 0;");
        check("яркость с округлением вверх", dim.frame().equals("F" + "808080" + "000000".repeat(7)));
        Interpreter off = run("leds 1; set 0 color #FFFFFF;");
        check("выключенный светодиод чёрный", off.frame().equals("F" + "000000".repeat(8)));
    }

    private static void testMainModes() {
        try {
            Path tmp = Files.createTempFile("glow-test", ".glow");
            Files.writeString(tmp, "leds 1; on 0;");
            ByteArrayOutputStream outBytes = new ByteArrayOutputStream();
            ByteArrayOutputStream errBytes = new ByteArrayOutputStream();
            PrintStream out = new PrintStream(outBytes, true, StandardCharsets.UTF_8);
            PrintStream err = new PrintStream(errBytes, true, StandardCharsets.UTF_8);

            int code = Main.run(new String[]{tmp.toString()}, out, err);
            String text = outBytes.toString(StandardCharsets.UTF_8);
            check("Main: успешный запуск", code == 0
                    && text.contains("LED 0 on")
                    && text.contains("Время завершения программы 0 ms."));

            errBytes.reset();
            code = Main.run(new String[]{tmp + ".missing"}, out, err);
            check("Main: файл не найден", code == 1
                    && errBytes.toString(StandardCharsets.UTF_8).contains("не удалось прочитать файл"));

            Files.deleteIfExists(tmp);
        } catch (Exception e) {
            check("Main: тесты без исключений", false);
        }
    }
}