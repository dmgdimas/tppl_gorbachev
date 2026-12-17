import java.util.List;

public final class Ast {
    private Ast() {
    }

    public static final class Program {
        public final int ledCount;
        public final int line;
        public final List<Stmt> body;

        public Program(int ledCount, int line, List<Stmt> body) {
            this.ledCount = ledCount;
            this.line = line;
            this.body = body;
        }
    }

    public static final class Target {
        public final boolean all;
        public final int index;
        public final int line;
        public final int column;

        public Target(boolean all, int index, int line, int column) {
            this.all = all;
            this.index = index;
            this.line = line;
            this.column = column;
        }
    }

    public abstract static class Stmt {
        public final int line;

        protected Stmt(int line) {
            this.line = line;
        }
    }

    public static final class SetColor extends Stmt {
        public final Target target;
        public final String color;

        public SetColor(int line, Target target, String color) {
            super(line);
            this.target = target;
            this.color = color;
        }
    }

    public static final class SetBrightness extends Stmt {
        public final Target target;
        public final int value;

        public SetBrightness(int line, Target target, int value) {
            super(line);
            this.target = target;
            this.value = value;
        }
    }

    public static final class TurnOn extends Stmt {
        public final Target target;

        public TurnOn(int line, Target target) {
            super(line);
            this.target = target;
        }
    }

    public static final class TurnOff extends Stmt {
        public final Target target;

        public TurnOff(int line, Target target) {
            super(line);
            this.target = target;
        }
    }

    public static final class Wait extends Stmt {
        public final int amount;
        public final String unit;

        public Wait(int line, int amount, String unit) {
            super(line);
            this.amount = amount;
            this.unit = unit;
        }

        public long millis() {
            return unit.equals("s") ? amount * 1000L : amount;
        }
    }

    public static final class Repeat extends Stmt {
        public final int count;
        public final List<Stmt> body;

        public Repeat(int line, int count, List<Stmt> body) {
            super(line);
            this.count = count;
            this.body = body;
        }
    }
}