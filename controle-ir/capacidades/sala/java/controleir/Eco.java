package controleir;

import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioRecord;
import android.media.AudioTrack;
import android.media.MicrophoneInfo;
import android.os.Looper;
import android.util.Pair;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.List;

/**
 * Sonar da sala: toca um sinal estéreo (PCM 16 bits, intercalado) pelos alto-falantes e grava o microfone BRUTO
 * (sem compressão) ao mesmo tempo, no mesmo processo. Roda como shell: CLASSPATH=eco.jar app_process / controleir.Eco
 * sinal.raw saida.wav [fontes 9,6,5,1] [canais 4,2,1] [taxa 48000] [margem_ms 1200]
 * Fontes: 9 UNPROCESSED, 6 VOICE_RECOGNITION, 5 CAMCORDER, 1 MIC. Imprime um JSON com o que abriu.
 */
public class Eco {
    static final StringBuffer avisos = new StringBuffer();

    static void aviso(String s) {
        if (avisos.length() > 0) avisos.append(" | ");
        avisos.append(s);
    }

    static String esc(String s) {
        if (s == null) return "";
        StringBuilder b = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c < 0x20) b.append(' ');
            else b.append(c);
        }
        return b.toString();
    }

    public static void main(String[] args) {
        String json;
        try {
            json = rodar(args);
        } catch (Throwable t) {
            json = "{\"erro\":\"" + esc(String.valueOf(t)) + "\",\"avisos\":\"" + esc(avisos.toString()) + "\"}";
        }
        System.out.println(json);
        System.out.flush();
        System.exit(0);
    }

    static AudioRecord abrir(int fonte, int taxa, int canais) {
        try {
            AudioFormat.Builder fb = new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setSampleRate(taxa);
            if (canais == 1) fb.setChannelMask(AudioFormat.CHANNEL_IN_MONO);
            else if (canais == 2) fb.setChannelMask(AudioFormat.CHANNEL_IN_STEREO);
            else fb.setChannelIndexMask((1 << canais) - 1);
            AudioRecord r = new AudioRecord.Builder().setAudioSource(fonte).setAudioFormat(fb.build())
                    .setBufferSizeInBytes(taxa * canais * 2).build();
            if (r.getState() == AudioRecord.STATE_INITIALIZED) return r;
            aviso("fonte " + fonte + "/" + canais + "c: estado " + r.getState());
            r.release();
        } catch (Throwable t) {
            aviso("fonte " + fonte + "/" + canais + "c: " + t);
        }
        return null;
    }

    static String rodar(String[] a) throws Exception {
        if (a.length < 2) throw new IllegalArgumentException("uso: Eco sinal.raw saida.wav [fontes] [canais] [taxa] [margem]");
        String sinalArq = a[0], saidaArq = a[1];
        String[] fontes = (a.length > 2 ? a[2] : "9,6,5,1").split(",");
        String[] canaisLista = (a.length > 3 ? a[3] : "2,1").split(",");
        int taxa = a.length > 4 ? Integer.parseInt(a[4]) : 48000;
        int margemMs = a.length > 5 ? Integer.parseInt(a[5]) : 1200;
        try {
            if (Looper.getMainLooper() == null) Looper.prepareMainLooper();
        } catch (Throwable t) {
            aviso("looper: " + t);
        }
        short[] sinal = lerPcm(sinalArq);

        AudioRecord rec = null;
        int fonte = -1;
        externo:
        for (String c : canaisLista) {
            for (String f : fontes) {
                rec = abrir(Integer.parseInt(f.trim()), taxa, Integer.parseInt(c.trim()));
                if (rec != null) {
                    fonte = Integer.parseInt(f.trim());
                    break externo;
                }
            }
        }
        if (rec == null) throw new IllegalStateException("nenhum microfone abriu");
        final int canais = rec.getChannelCount();

        int minOut = AudioTrack.getMinBufferSize(taxa, AudioFormat.CHANNEL_OUT_STEREO, AudioFormat.ENCODING_PCM_16BIT);
        AudioTrack trk = new AudioTrack(AudioManager.STREAM_MUSIC, taxa, AudioFormat.CHANNEL_OUT_STEREO,
                AudioFormat.ENCODING_PCM_16BIT, Math.max(minOut * 4, 65536), AudioTrack.MODE_STREAM);
        if (trk.getState() != AudioTrack.STATE_INITIALIZED) {
            rec.release();
            throw new IllegalStateException("o alto-falante não abriu (estado " + trk.getState() + ")");
        }

        final int total = (sinal.length / 2 + taxa / 2 + taxa * margemMs / 1000) * canais;
        final short[] grav = new short[total];
        final int[] lidos = {0};
        final AudioRecord fr = rec;
        rec.startRecording();
        final long tRec = System.currentTimeMillis();
        if (rec.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) aviso("gravação não começou");
        Thread t = new Thread(new Runnable() {
            public void run() {
                int pos = 0;
                while (pos < total) {
                    int n = fr.read(grav, pos, Math.min(4096, total - pos));
                    if (n <= 0) {
                        aviso("read " + n);
                        break;
                    }
                    pos += n;
                }
                lidos[0] = pos;
            }
        });
        t.setPriority(Thread.MAX_PRIORITY);
        t.start();
        Thread.sleep(500);
        trk.play();
        final long tPlay = System.currentTimeMillis();
        int p = 0;
        while (p < sinal.length) {
            int n = trk.write(sinal, p, Math.min(8192, sinal.length - p));
            if (n <= 0) {
                aviso("write " + n);
                break;
            }
            p += n;
        }
        t.join(120000);
        String fx = efeitos(rec.getAudioSessionId());
        String mics = microfones(rec);
        String rotaMic = rota(rec.getRoutedDevice());
        String rotaAlto = rota(trk.getRoutedDevice());
        rec.stop();
        rec.release();
        trk.stop();
        trk.release();
        int n = lidos[0] - lidos[0] % canais;
        gravarWav(saidaArq, grav, n, canais, taxa);

        StringBuilder pico = new StringBuilder("["), sat = new StringBuilder("[");
        for (int c = 0; c < canais; c++) {
            int m = 0, s = 0;
            for (int i = c; i < n; i += canais) {
                int v = Math.abs((int) grav[i]);
                if (v > m) m = v;
                if (v >= 32700) s++;
            }
            if (c > 0) {
                pico.append(',');
                sat.append(',');
            }
            pico.append(m);
            sat.append(s);
        }
        return "{\"fonte\":" + fonte + ",\"canais\":" + canais + ",\"taxa\":" + taxa + ",\"quadros\":" + (n / canais)
                + ",\"tocado\":" + (p / 2) + ",\"pico\":" + pico + "],\"saturadas\":" + sat + "],\"mics\":" + mics
                + ",\"rota_mic\":" + rotaMic + ",\"rota_alto\":" + rotaAlto + ",\"t_rec_ms\":" + tRec
                + ",\"t_play_ms\":" + tPlay + ",\"efeitos\":" + fx + ",\"avisos\":\"" + esc(avisos.toString()) + "\"}";
    }

    /** Ganho automático, cancelamento de eco e supressão de ruído na sessão do gravador: disponível no aparelho e
     *  ligado ou não. Lido depois da gravação, para a consulta não mexer na medição. */
    static String efeitos(int sessao) {
        return "{\"agc\":" + efeito(0, sessao) + ",\"aec\":" + efeito(1, sessao) + ",\"ns\":" + efeito(2, sessao) + "}";
    }

    static String efeito(int tipo, int sessao) {
        try {
            boolean disp;
            android.media.audiofx.AudioEffect e = null;
            if (tipo == 0) {
                disp = android.media.audiofx.AutomaticGainControl.isAvailable();
                if (disp) e = android.media.audiofx.AutomaticGainControl.create(sessao);
            } else if (tipo == 1) {
                disp = android.media.audiofx.AcousticEchoCanceler.isAvailable();
                if (disp) e = android.media.audiofx.AcousticEchoCanceler.create(sessao);
            } else {
                disp = android.media.audiofx.NoiseSuppressor.isAvailable();
                if (disp) e = android.media.audiofx.NoiseSuppressor.create(sessao);
            }
            String ativo = "null";
            if (e != null) {
                ativo = String.valueOf(e.getEnabled());
                e.release();
            }
            return "{\"disponivel\":" + disp + ",\"ativo\":" + ativo + "}";
        } catch (Throwable t) {
            return "{\"erro\":\"" + esc(String.valueOf(t)) + "\"}";
        }
    }

    static String microfones(AudioRecord r) {
        StringBuilder b = new StringBuilder("[");
        try {
            List<MicrophoneInfo> l = r.getActiveMicrophones();
            for (int i = 0; i < l.size(); i++) {
                MicrophoneInfo m = l.get(i);
                if (i > 0) b.append(',');
                MicrophoneInfo.Coordinate3F p = m.getPosition();
                MicrophoneInfo.Coordinate3F o = m.getOrientation();
                b.append("{\"desc\":\"").append(esc(m.getDescription())).append("\",\"id\":").append(m.getId())
                        .append(",\"tipo\":").append(m.getType()).append(",\"end\":\"").append(esc(m.getAddress()))
                        .append("\",\"local\":").append(m.getLocation()).append(",\"grupo\":").append(m.getGroup())
                        .append(",\"indice\":").append(m.getIndexInTheGroup())
                        .append(",\"pos\":[").append(num(p.x)).append(',').append(num(p.y)).append(',').append(num(p.z))
                        .append("],\"ori\":[").append(num(o.x)).append(',').append(num(o.y)).append(',')
                        .append(num(o.z)).append("],\"dir\":").append(m.getDirectionality()).append(",\"canais\":\"");
                List<Pair<Integer, Integer>> cm = m.getChannelMapping();
                if (cm != null) for (Pair<Integer, Integer> pr : cm) b.append(pr.first).append(':').append(pr.second).append(' ');
                b.append("\"}");
            }
        } catch (Throwable t) {
            aviso("microfones: " + t);
        }
        return b.append(']').toString();
    }

    static String num(float f) {
        if (Float.isNaN(f) || Float.isInfinite(f) || Math.abs(f) > 1e6) return "null";
        return String.valueOf(f);
    }

    static String rota(AudioDeviceInfo d) {
        if (d == null) return "null";
        String end = "";
        try {
            end = d.getAddress();
        } catch (Throwable t) {
            end = "";
        }
        return "{\"tipo\":" + d.getType() + ",\"nome\":\"" + esc(String.valueOf(d.getProductName())) + "\",\"end\":\""
                + esc(end) + "\",\"id\":" + d.getId() + "}";
    }

    static short[] lerPcm(String arq) throws IOException {
        File f = new File(arq);
        byte[] b = new byte[(int) f.length()];
        DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(f)));
        try {
            in.readFully(b);
        } finally {
            in.close();
        }
        short[] s = new short[b.length / 2];
        for (int i = 0; i < s.length; i++) s[i] = (short) ((b[2 * i] & 0xff) | (b[2 * i + 1] << 8));
        return s;
    }

    static void le32(OutputStream o, int v) throws IOException {
        o.write(v & 0xff);
        o.write((v >> 8) & 0xff);
        o.write((v >> 16) & 0xff);
        o.write((v >> 24) & 0xff);
    }

    static void le16(OutputStream o, int v) throws IOException {
        o.write(v & 0xff);
        o.write((v >> 8) & 0xff);
    }

    static void gravarWav(String arq, short[] d, int n, int canais, int taxa) throws IOException {
        OutputStream o = new BufferedOutputStream(new FileOutputStream(arq), 1 << 16);
        try {
            int bytes = n * 2;
            o.write(new byte[]{'R', 'I', 'F', 'F'});
            le32(o, 36 + bytes);
            o.write(new byte[]{'W', 'A', 'V', 'E', 'f', 'm', 't', ' '});
            le32(o, 16);
            le16(o, 1);
            le16(o, canais);
            le32(o, taxa);
            le32(o, taxa * canais * 2);
            le16(o, canais * 2);
            le16(o, 16);
            o.write(new byte[]{'d', 'a', 't', 'a'});
            le32(o, bytes);
            byte[] buf = new byte[8192];
            int k = 0;
            for (int i = 0; i < n; i++) {
                buf[k++] = (byte) d[i];
                buf[k++] = (byte) (d[i] >> 8);
                if (k == buf.length) {
                    o.write(buf);
                    k = 0;
                }
            }
            o.write(buf, 0, k);
        } finally {
            o.close();
        }
    }
}
