import java.util.ArrayList;
import java.util.List;

public class Parser {
    private final List<Token> tokens;
    private int pos;

    public Parser(List<Token> tokens) {
        this.tokens = tokens;
    }

    private Token current() {
        return tokens.get(pos);
    }

    private Token advance() {
        Token token = current();
        if (token.type != TokenType.EOF) {
            pos++;
        }
        return token;
    }

    private Token expect(TokenType type, String what) {
        Token token = current();
        if (token.type != type) {
            throw new GlowException("ожидался " + what + ", найдено " + describe(token),
                    token.line, token.column);
        }
        return advance();
    }

    private static String describe(Token token) {
        return token.type == TokenType.EOF ? "конец файла" : "'" + token.text + "'";
    }

    private int integer(Token token) {
        try {
            return Integer.parseInt(token.text);
        } catch (NumberFormatException e) {
            throw new GlowException("число слишком большое: " + token.text, token.line, token.column);
        }
    }

    public Ast.Program program() {
        Token leds = expect(TokenType.LEDS, "'leds'");
        Token count = expect(TokenType.INT, "количество светодиодов");
        expect(TokenType.SEMI, "';'");
        List<Ast.Stmt> body = statements();
        expect(TokenType.EOF, "конец программы");
        return new Ast.Program(integer(count), leds.line, body);
    }

    private List<Ast.Stmt> statements() {
        List<Ast.Stmt> list = new ArrayList<>();
        while (current().type != TokenType.EOF && current().type != TokenType.RBRACE) {
            list.add(statement());
        }
        return list;
    }

    private Ast.Stmt statement() {
        switch (current().type) {
            case SET:
                return set();
            case ON:
                return turn(true);
            case OFF:
                return turn(false);
            case WAIT:
                return waitStatement();
            case REPEAT:
                return repeat();
            default:
                Token token = current();
                throw new GlowException("ожидалась команда, найдено " + describe(token),
                        token.line, token.column);
        }
    }

    private Ast.Stmt set() {
        Token set = advance();
        Ast.Target target = target();
        Token property = current();
        if (property.type == TokenType.COLOR) {
            advance();
            Token color = expect(TokenType.COLOR_LITERAL, "цвет вида #RRGGBB");
            expect(TokenType.SEMI, "';'");
            return new Ast.SetColor(set.line, target, color.text);
        }
        if (property.type == TokenType.BRIGHTNESS) {
            advance();
            Token value = expect(TokenType.INT, "значение яркости");
            expect(TokenType.PERCENT, "'%'");
            expect(TokenType.SEMI, "';'");
            return new Ast.SetBrightness(set.line, target, integer(value));
        }
        throw new GlowException("ожидалось 'color' или 'brightness', найдено " + describe(property),
                property.line, property.column);
    }

    private Ast.Target target() {
        Token token = current();
        if (token.type == TokenType.ALL) {
            advance();
            return new Ast.Target(true, -1, token.line, token.column);
        }
        if (token.type == TokenType.INT) {
            advance();
            return new Ast.Target(false, integer(token), token.line, token.column);
        }
        throw new GlowException("ожидался индекс светодиода или 'all', найдено " + describe(token),
                token.line, token.column);
    }

    private Ast.Stmt turn(boolean on) {
        Token command = advance();
        Ast.Target target = target();
        expect(TokenType.SEMI, "';'");
        return on ? new Ast.TurnOn(command.line, target) : new Ast.TurnOff(command.line, target);
    }

    private Ast.Stmt waitStatement() {
        Token command = advance();
        Token amount = expect(TokenType.INT, "длительность");
        Token unit = current();
        if (unit.type != TokenType.MS && unit.type != TokenType.S) {
            throw new GlowException("ожидалась единица времени 'ms' или 's', найдено " + describe(unit),
                    unit.line, unit.column);
        }
        advance();
        expect(TokenType.SEMI, "';'");
        return new Ast.Wait(command.line, integer(amount), unit.text);
    }

    private Ast.Stmt repeat() {
        Token command = advance();
        Token count = expect(TokenType.INT, "число повторений");
        expect(TokenType.LBRACE, "'{'");
        List<Ast.Stmt> body = statements();
        expect(TokenType.RBRACE, "'}'");
        if (current().type == TokenType.SEMI) {
            advance();
        }
        return new Ast.Repeat(command.line, integer(count), body);
    }
}