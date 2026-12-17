import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class Main {
    public static void main(String[] args) {
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        PrintStream err = new PrintStream(System.err, true, StandardCharsets.UTF_8);
        System.exit(run(args, out, err));
    }

    public static int run(String[] args, PrintStream out, PrintStream err) {
        String file = null;
        String port = null;
        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            if (arg.equals("--device") || arg.equals("-d")) {
                if (i + 1 == args.length) {
                    err.println("не указан порт после " + arg);
                    return 1;
                }
                port = args[++i];
            } else if (arg.equals("--help") || arg.equals("-h")) {
                usage(out);
                return 0;
            } else if (file == null) {
                file = arg;
            } else {
                err.println("лишний аргумент: " + arg);
                return 1;
            }
        }
        if (file == null) {
            usage(err);
            return 1;
        }

        String source;
        try {
            source = Files.readString(Path.of(file), StandardCharsets.UTF_8);
        } catch (IOException e) {
            err.println("не удалось прочитать файл '" + file + "': " + e.getMessage());
            return 1;
        }

        Device device = null;
        try {
            Ast.Program program = new Parser(new Lexer(source).tokenize()).program();
            List<GlowException> errors = new SemanticChecker().check(program);
            if (!errors.isEmpty()) {
                for (GlowException error : errors) {
                    err.println(error.format());
                }
                return 1;
            }
            if (port != null) {
                device = new Device(port);
            }
            Interpreter interpreter = new Interpreter(out, device);
            long total = interpreter.run(program);
            if (device == null) {
                out.println("Время завершения программы " + total + " ms.");
            }
            return 0;
        } catch (GlowException e) {
            err.println(e.format());
            return 1;
        } catch (IOException e) {
            err.println("ошибка ввода-вывода: " + e.getMessage());
            return 1;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            err.println("исполнение прервано");
            return 1;
        } finally {
            if (device != null) {
                try {
                    device.close();
                } catch (IOException e) {
                    err.println("не удалось закрыть порт: " + e.getMessage());
                }
            }
        }
    }

    private static void usage(PrintStream out) {
        out.println("Использование: java -cp out glow.Main [--device ПОРТ] программа.glow");
        out.println("  без --device  режим симуляции: трасса состояний и виртуальное время");
        out.println("  --device      режим устройства: кадры в порт и реальные задержки");
    }
}