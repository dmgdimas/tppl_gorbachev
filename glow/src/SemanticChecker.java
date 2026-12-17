import java.util.ArrayList;
import java.util.List;

public class SemanticChecker {
    public static final int MAX_WAIT_MS = 60000;

    private final List<GlowException> errors = new ArrayList<>();
    private int ledCount;

    public List<GlowException> check(Ast.Program program) {
        ledCount = program.ledCount;
        if (ledCount <= 0) {
            errors.add(new GlowException("количество светодиодов должно быть положительным, задано "
                    + ledCount, program.line, 0));
        }
        for (Ast.Stmt statement : program.body) {
            checkStatement(statement);
        }
        return errors;
    }

    private void checkStatement(Ast.Stmt statement) {
        if (statement instanceof Ast.SetColor) {
            checkTarget(((Ast.SetColor) statement).target);
        } else if (statement instanceof Ast.SetBrightness) {
            Ast.SetBrightness set = (Ast.SetBrightness) statement;
            checkTarget(set.target);
            if (set.value < 0 || set.value > 100) {
                errors.add(new GlowException("яркость " + set.value + "% вне диапазона 0-100%",
                        set.line, 0));
            }
        } else if (statement instanceof Ast.TurnOn) {
            checkTarget(((Ast.TurnOn) statement).target);
        } else if (statement instanceof Ast.TurnOff) {
            checkTarget(((Ast.TurnOff) statement).target);
        } else if (statement instanceof Ast.Wait) {
            Ast.Wait wait = (Ast.Wait) statement;
            if (wait.millis() > MAX_WAIT_MS) {
                errors.add(new GlowException("длительность " + wait.millis() + "ms превышает предел "
                        + MAX_WAIT_MS + "ms", wait.line, 0));
            }
        } else if (statement instanceof Ast.Repeat) {
            for (Ast.Stmt inner : ((Ast.Repeat) statement).body) {
                checkStatement(inner);
            }
        }
    }

    private void checkTarget(Ast.Target target) {
        if (ledCount > 0 && !target.all && (target.index < 0 || target.index >= ledCount)) {
            errors.add(new GlowException("индекс светодиода " + target.index + " вне диапазона 0.."
                    + (ledCount - 1), target.line, 0));
        }
    }
}