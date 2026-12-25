import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;

public class Device implements AutoCloseable {
    private final BufferedReader in;
    private final BufferedWriter out;

    public Device(String path) throws IOException {
        configurePort(path);
        in = new BufferedReader(new InputStreamReader(
                new FileInputStream(path), StandardCharsets.US_ASCII));
        out = new BufferedWriter(new OutputStreamWriter(
                new FileOutputStream(path), StandardCharsets.US_ASCII));
        waitReady();
    }

    private static void configurePort(String path) throws IOException {
        Process process = new ProcessBuilder(
                "stty", "-F", path, "115200", "raw", "-echo",
                "cs8", "-cstopb", "-parenb", "-crtscts")
                .redirectErrorStream(true)
                .start();
        int code;
        try {
            code = process.waitFor();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("настройка порта прервана", e);
        }
        if (code != 0) {
            String message = new String(process.getInputStream().readAllBytes(),
                    StandardCharsets.UTF_8).trim();
            throw new IOException("не удалось настроить порт: "
                    + (message.isEmpty() ? "stty завершился с кодом " + code : message));
        }
    }

    private void waitReady() throws IOException {
        String line;
        while ((line = in.readLine()) != null) {
            if (line.contains("READY")) {
                return;
            }
        }
        throw new IOException("устройство не ответило READY");
    }

    public void send(String frame) throws IOException {
        out.write(frame + "\n");
        out.flush();
        String answer;
        do {
            answer = in.readLine();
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
        in.close();
        out.close();
    }
}