import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Lexer {
    private static final Map<String, TokenType> KEYWORDS = new HashMap<>();

    static {
        KEYWORDS.put("leds", TokenType.LEDS);
        KEYWORDS.put("set", TokenType.SET);
        KEYWORDS.put("color", TokenType.COLOR);
        KEYWORDS.put("brightness", TokenType.BRIGHTNESS);
        KEYWORDS.put("on", TokenType.ON);
        KEYWORDS.put("off", TokenType.OFF);
        KEYWORDS.put("wait", TokenType.WAIT);
        KEYWORDS.put("repeat", TokenType.REPEAT);
        KEYWORDS.put("all", TokenType.ALL);
        KEYWORDS.put("ms", TokenType.MS);
        KEYWORDS.put("s", TokenType.S);
    }

    private final String text;
    private int pos;
    private int line = 1;
    private int column = 1;

    public Lexer(String text) {
        this.text = text;
    }

    public List<Token> tokenize() {
        List<Token> tokens = new ArrayList<>();
        Token token;
        do {
            token = next();
            tokens.add(token);
        } while (token.type != TokenType.EOF);
        return tokens;
    }

    private char current() {
        return pos < text.length() ? text.charAt(pos) : '\0';
    }

    private char lookahead(int shift) {
        int index = pos + shift;
        return index < text.length() ? text.charAt(index) : '\0';
    }

    private void forward() {
        if (current() == '\n') {
            line++;
            column = 1;
        } else {
            column++;
        }
        pos++;
    }

    private void skip() {
        while (true) {
            char c = current();
            if (c == ' ' || c == '\t' || c == '\r' || c == '\n') {
                forward();
            } else if (c == '/' && lookahead(1) == '/') {
                while (current() != '\0' && current() != '\n') {
                    forward();
                }
            } else {
                return;
            }
        }
    }

    private static boolean isDigit(char c) {
        return c >= '0' && c <= '9';
    }

    private static boolean isLetter(char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
    }

    private static boolean isHex(char c) {
        return isDigit(c) || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
    }

    private Token next() {
        skip();
        int startLine = line;
        int startColumn = column;
        char c = current();
        if (c == '\0') {
            return new Token(TokenType.EOF, "", startLine, startColumn);
        }
        if (isDigit(c)) {
            int start = pos;
            while (isDigit(current())) {
                forward();
            }
            return new Token(TokenType.INT, text.substring(start, pos), startLine, startColumn);
        }
        if (isLetter(c)) {
            int start = pos;
            while (isLetter(current()) || isDigit(current())) {
                forward();
            }
            String word = text.substring(start, pos);
            TokenType type = KEYWORDS.get(word);
            if (type == null) {
                throw new GlowException("неизвестное слово '" + word + "'", startLine, startColumn);
            }
            return new Token(type, word, startLine, startColumn);
        }
        if (c == '#') {
            return color(startLine, startColumn);
        }
        if (c == ';') {
            forward();
            return new Token(TokenType.SEMI, ";", startLine, startColumn);
        }
        if (c == '{') {
            forward();
            return new Token(TokenType.LBRACE, "{", startLine, startColumn);
        }
        if (c == '}') {
            forward();
            return new Token(TokenType.RBRACE, "}", startLine, startColumn);
        }
        if (c == '%') {
            forward();
            return new Token(TokenType.PERCENT, "%", startLine, startColumn);
        }
        throw new GlowException("недопустимый символ '" + c + "'", startLine, startColumn);
    }

    private Token color(int startLine, int startColumn) {
        forward();
        int start = pos;
        while (isLetter(current()) || isDigit(current())) {
            forward();
        }
        String body = text.substring(start, pos);
        boolean valid = body.length() == 6;
        for (int i = 0; valid && i < body.length(); i++) {
            valid = isHex(body.charAt(i));
        }
        if (!valid) {
            throw new GlowException("неверный цветовой литерал '#" + body + "', ожидалось #RRGGBB",
                    startLine, startColumn);
        }
        return new Token(TokenType.COLOR_LITERAL, "#" + body, startLine, startColumn);
    }
}