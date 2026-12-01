package medibook;

import java.math.BigDecimal;
import java.util.Locale;

public final class PatientApi {
    private PatientApi() {
    }

    public static String escapeHtml(String value) {
        if (value == null) {
            return "";
        }

        StringBuilder escaped = new StringBuilder(value.length());
        for (int i = 0; i < value.length(); i++) {
            char character = value.charAt(i);
            switch (character) {
                case '&':
                    escaped.append("&amp;");
                    break;
                case '<':
                    escaped.append("&lt;");
                    break;
                case '>':
                    escaped.append("&gt;");
                    break;
                case '"':
                    escaped.append("&quot;");
                    break;
                case '\'':
                    escaped.append("&#39;");
                    break;
                default:
                    escaped.append(character);
            }
        }
        return escaped.toString();
    }

    public static String money(String raw) {
        if (raw == null || raw.isBlank()) {
            return "";
        }
        try {
            return String.format(Locale.US, "%.2f EGP", new BigDecimal(raw));
        } catch (NumberFormatException ex) {
            return escapeHtml(raw);
        }
    }
}
