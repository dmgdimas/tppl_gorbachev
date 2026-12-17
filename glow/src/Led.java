public class Led {
    public boolean on;
    public int red;
    public int green;
    public int blue;
    public int brightness = 100;

    public void setColor(String color) {
        red = Integer.parseInt(color.substring(1, 3), 16);
        green = Integer.parseInt(color.substring(3, 5), 16);
        blue = Integer.parseInt(color.substring(5, 7), 16);
    }

    public String color() {
        return String.format("#%02X%02X%02X", red, green, blue);
    }

    private int scaled(int component) {
        return (component * brightness + 99) / 100;
    }

    public String frameColor() {
        if (!on) {
            return "000000";
        }
        return String.format("%02X%02X%02X", scaled(red), scaled(green), scaled(blue));
    }

    public String trace(int index, long time) {
        return time + "ms: LED " + index + " " + (on ? "on" : "off")
                + ", color " + color() + ", brightness " + brightness + "%";
    }
}