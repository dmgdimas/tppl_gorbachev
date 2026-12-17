public class GlowException extends RuntimeException {
    public final int line;
    public final int column;

    public GlowException(String message, int line, int column) {
        super(message);
        this.line = line;
        this.column = column;
    }

    public String format() {
        if (column > 0) {
            return "Строка " + line + ", столбец " + column + ": " + getMessage();
        }
        return "Строка " + line + ": " + getMessage();
    }
}