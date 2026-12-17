import java.io.IOException;
import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;

public class Interpreter {
    public static final int FRAME_LEDS = 8;

    private final List<Led> leds = new ArrayList<>();
    private final PrintStream out;
    private final Device device;
    private long time;

    public Interpreter(PrintStream out, Device device) {
        this.out = out;
        this.device = device;
    }

    public long run(Ast.Program program) throws IOException, InterruptedException {
        for (int i = 0; i < program.ledCount; i++) {
            leds.add(new Led());
        }
        publish();
        for (Ast.Stmt statement : program.body) {
            exec(statement);
        }
        return time;
    }

    public List<Led> leds() {
        return leds;
    }

    public long time() {
        return time;
    }

    private void exec(Ast.Stmt statement) throws IOException, InterruptedException {
        if (statement instanceof Ast.SetColor) {
            Ast.SetColor set = (Ast.SetColor) statement;
            for (Led led : targets(set.target)) {
                led.setColor(set.color);
            }
            publish();
        } else if (statement instanceof Ast.SetBrightness) {
            Ast.SetBrightness set = (Ast.SetBrightness) statement;
            for (Led led : targets(set.target)) {
                led.brightness = set.value;
            }
            publish();
        } else if (statement instanceof Ast.TurnOn) {
            for (Led led : targets(((Ast.TurnOn) statement).target)) {
                led.on = true;
            }
            publish();
        } else if (statement instanceof Ast.TurnOff) {
            for (Led led : targets(((Ast.TurnOff) statement).target)) {
                led.on = false;
            }
            publish();
        } else if (statement instanceof Ast.Wait) {
            long millis = ((Ast.Wait) statement).millis();
            time += millis;
            if (device != null && millis > 0) {
                Thread.sleep(millis);
            }
        } else if (statement instanceof Ast.Repeat) {
            Ast.Repeat repeat = (Ast.Repeat) statement;
            for (int i = 0; i < repeat.count; i++) {
                for (Ast.Stmt inner : repeat.body) {
                    exec(inner);
                }
            }
        }
    }

    private List<Led> targets(Ast.Target target) {
        if (target.all) {
            return leds;
        }
        return List.of(leds.get(target.index));
    }

    private void publish() throws IOException {
        if (device == null) {
            for (int i = 0; i < leds.size(); i++) {
                out.println(leds.get(i).trace(i, time));
            }
        } else {
            device.send(frame());
        }
    }

    public String frame() {
        StringBuilder builder = new StringBuilder("F");
        for (int i = 0; i < FRAME_LEDS; i++) {
            builder.append(i < leds.size() ? leds.get(i).frameColor() : "000000");
        }
        return builder.toString();
    }
}