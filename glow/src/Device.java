import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;

public class Device implements AutoCloseable {
    private final RandomAccessFile port;

    public Device(String path) throws IOException {
        port = new RandomAccessFile(path, "rw");
    }

    public void send(String frame) throws IOException {
        port.write((frame + "\n").getBytes(StandardCharsets.US_ASCII));
        String answer;
        do {
            answer = port.readLine();
            if (answer == null) {
                throw new IOException("устройство закрыло соединение");
            }
            answer = answer.trim();
        } while (!answer.equals("OK") && !answer.equals("ERR"));
        if (answer.equals("ERR")) {
            throw new IOException("устройство ответило ERR на кадр " + frame);
        }
    }

    @Override
    public void close() throws IOException {
        port.close();
    }
}