import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;

public class Device implements AutoCloseable {
    private final RandomAccessFile port;

    public Device(String path) throws IOException {
        port = new RandomAccessFile(path, "rw");
        waitReady();
    }

    private void waitReady() throws IOException {
        String line;
        while ((line = port.readLine()) != null) {
            if (line.contains("READY")) {
                return;
            }
        }
        throw new IOException("устройство не ответило READY");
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
        } while (!answer.endsWith("OK") && !answer.endsWith("ERR"));
        if (answer.endsWith("ERR")) {
            throw new IOException("устройство ответило ERR на кадр " + frame);
        }
    }

    @Override
    public void close() throws IOException {
        port.close();
    }
}