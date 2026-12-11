package com.talentpilot.focus;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import org.json.JSONException;
import org.json.JSONObject;

/** Minimal JSON client for TalentPilot's /api/focus/device/* endpoints. Call off the main thread. */
final class Api {
    private Api() {}

    static final class Error extends Exception {
        final int status;

        Error(int status, String message) {
            super(message);
            this.status = status;
        }
    }

    /** Normalise what the student typed: scheme defaults to https, no trailing slash. */
    static String normaliseServer(String s) {
        String t = s.trim();
        while (t.endsWith("/")) t = t.substring(0, t.length() - 1);
        if (!t.startsWith("http://") && !t.startsWith("https://")) t = "https://" + t;
        return t;
    }

    static JSONObject call(String server, String method, String path, String token, JSONObject body) throws Error {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(server + "/api" + path).openConnection();
            c.setRequestMethod(method);
            c.setConnectTimeout(10_000);
            c.setReadTimeout(15_000);
            c.setRequestProperty("Accept", "application/json");
            if (token != null && !token.isEmpty()) c.setRequestProperty("Authorization", "Focus " + token);
            if (body != null) {
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                try (OutputStream o = c.getOutputStream()) {
                    o.write(body.toString().getBytes(StandardCharsets.UTF_8));
                }
            }
            int code = c.getResponseCode();
            String text = read(code >= 400 ? c.getErrorStream() : c.getInputStream());
            JSONObject json = text.isEmpty() ? new JSONObject() : new JSONObject(text);
            if (code >= 400) throw new Error(code, message(json, code));
            return json;
        } catch (IOException e) {
            throw new Error(0, "Can't reach TalentPilot. Check your connection.");
        } catch (JSONException e) {
            throw new Error(0, "Unexpected reply from the server. Is the address right?");
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private static String message(JSONObject json, int code) {
        Object d = json.opt("detail");
        if (d instanceof String) return (String) d;
        if (code == 422) return "The server didn't accept that.";
        if (code == 429) return "Too many tries. Wait a minute.";
        return "Request failed (" + code + ")";
    }

    private static String read(InputStream in) throws IOException {
        if (in == null) return "";
        try (InputStream i = in; ByteArrayOutputStream b = new ByteArrayOutputStream()) {
            byte[] buf = new byte[8192];
            int n;
            while ((n = i.read(buf)) > 0) {
                if (b.size() > 1_000_000) throw new IOException("response too large");
                b.write(buf, 0, n);
            }
            return b.toString("UTF-8");
        }
    }
}
