<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.PatientApi" %>
<%@ page import="com.fasterxml.jackson.databind.JsonNode" %>
<%@ page import="com.fasterxml.jackson.databind.ObjectMapper" %>
<%@ page import="java.io.IOException" %>
<%@ page import="java.net.URI" %>
<%@ page import="java.net.URLEncoder" %>
<%@ page import="java.net.http.HttpClient" %>
<%@ page import="java.net.http.HttpRequest" %>
<%@ page import="java.net.http.HttpResponse" %>
<%@ page import="java.nio.charset.StandardCharsets" %>
<%@ page import="java.time.Duration" %>
<%!
    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String DOCTOR_SERVICE_URL =
            System.getenv().getOrDefault("DOCTOR_SERVICE_URL", "http://localhost:5002");

    private static HttpResponse<String> getDoctorService(String path)
            throws IOException, InterruptedException {
        String base = DOCTOR_SERVICE_URL.endsWith("/")
                ? DOCTOR_SERVICE_URL.substring(0, DOCTOR_SERVICE_URL.length() - 1)
                : DOCTOR_SERVICE_URL;
        HttpRequest serviceRequest = HttpRequest.newBuilder()
                .uri(URI.create(base + path))
                .timeout(Duration.ofSeconds(3))
                .GET()
                .build();
        return HTTP.send(serviceRequest, HttpResponse.BodyHandlers.ofString());
    }

    private static String apiError(HttpResponse<String> response, String fallback) {
        try {
            String message = JSON.readTree(response.body()).path("error").path("message").asText();
            return message.isBlank() ? fallback : message;
        } catch (Exception ignored) {
            return fallback;
        }
    }
%>
<%
    if (session.getAttribute("patientId") == null) {
        response.sendRedirect(request.getContextPath() + "/login.jsp");
        return;
    }

    String ctx = request.getContextPath();
    String doctorId = request.getParameter("doctor_id");
    String date = request.getParameter("date");
    if (date == null) {
        date = "";
    } else {
        date = date.trim();
    }

    String error = null;
    JsonNode doctors = null;
    JsonNode doctor = null;
    JsonNode slots = null;

    try {
        if (doctorId == null || doctorId.isBlank()) {
            HttpResponse<String> listResponse = getDoctorService("/api/doctors");
            if (listResponse.statusCode() == 200) {
                doctors = JSON.readTree(listResponse.body());
            } else {
                error = apiError(listResponse, "Could not load doctors.");
            }
        } else {
            HttpResponse<String> doctorResponse = getDoctorService("/api/doctors/" + doctorId);
            if (doctorResponse.statusCode() != 200) {
                error = apiError(doctorResponse, "Doctor not found.");
            } else {
                doctor = JSON.readTree(doctorResponse.body());
                String slotsPath = "/api/doctors/" + doctorId + "/slots";
                if (!date.isEmpty()) {
                    slotsPath += "?date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
                }
                HttpResponse<String> slotsResponse = getDoctorService(slotsPath);
                if (slotsResponse.statusCode() == 200) {
                    slots = JSON.readTree(slotsResponse.body());
                } else {
                    error = apiError(slotsResponse, "Could not load slots.");
                }
            }
        }
    } catch (IOException ex) {
        getServletContext().log("Doctor service request failed", ex);
        error = "Doctor service is unavailable. Please try again.";
    } catch (InterruptedException ex) {
        Thread.currentThread().interrupt();
        getServletContext().log("Doctor service request was interrupted", ex);
        error = "Doctor service is unavailable. Please try again.";
    } catch (IllegalArgumentException ex) {
        getServletContext().log("Invalid doctor service URL", ex);
        error = "Doctor service is unavailable. Please try again.";
    }
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Available slots – MediBook-T</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="<%= ctx %>/css/auth.css">
  <style>
    .card.wide { width: min(100%, 640px); }
    .meta { margin: 0 0 22px; color: #5d737a; }
    .doctor-list { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
    .doctor-list a {
      display: block;
      padding: 14px 16px;
      border: 1px solid #dce7e9;
      border-radius: 10px;
      color: inherit;
      text-decoration: none;
    }
    .doctor-list a:hover { border-color: #207b89; }
    .doctor-list strong { display: block; margin-bottom: 4px; }
    .slot-grid { display: flex; flex-wrap: wrap; gap: 10px; margin: 0; padding: 0; list-style: none; }
    .slot-grid li {
      min-width: 88px;
      padding: 12px 14px;
      border: 1px solid #bdcdd1;
      border-radius: 8px;
      text-align: center;
      background: #fff;
    }
    .slot-grid .time { display: block; font-weight: 700; }
    .slot-grid .day { display: block; margin-top: 4px; color: #5d737a; font-size: 13px; }
    .filters { display: flex; gap: 10px; align-items: end; margin: 0 0 22px; }
    .filters .field { flex: 1; margin: 0; }
    .filters .btn { width: auto; margin: 0; padding: 12px 18px; }
  </style>
</head>
<body>
<div class="shell">

  <aside class="brand-panel">
    <p class="brand-name">MediBook-T</p>
    <div>
      <h2 class="brand-line">Pick a time slot.</h2>
      <p class="brand-sub">Available times come from the Doctor &amp; Schedule service. Booking will come in a later phase.</p>
    </div>
    <ul class="slots" aria-hidden="true">
      <li>10:00</li>
      <li class="picked">10:30</li>
      <li>11:00</li>
      <li>11:30</li>
    </ul>
  </aside>

  <main class="form-panel">
    <div class="card wide">
      <% if (doctor != null) { %>
        <h1><%= PatientApi.escapeHtml(doctor.path("name").asText()) %></h1>
        <p class="meta">
          <%= PatientApi.escapeHtml(doctor.path("specialty").asText()) %>
          · Room <%= PatientApi.escapeHtml(doctor.path("room").asText()) %>
          · Fee <%= PatientApi.escapeHtml(doctor.path("consultation_fee").asText()) %> EGP
        </p>
        <form class="filters" method="get" action="<%= ctx %>/slots.jsp">
          <input type="hidden" name="doctor_id" value="<%= PatientApi.escapeHtml(doctor.path("doctor_id").asText()) %>">
          <div class="field">
            <label for="date">Date (optional)</label>
            <input id="date" name="date" type="date" value="<%= PatientApi.escapeHtml(date) %>">
          </div>
          <button class="btn" type="submit">Filter</button>
        </form>
      <% } else { %>
        <h1>Choose a doctor</h1>
        <p class="lead">Then you will see their available slots.</p>
      <% } %>

      <% if (error != null) { %>
        <div class="alert error" role="alert"><%= PatientApi.escapeHtml(error) %></div>
      <% } %>

      <% if (doctors != null) { %>
        <% if (!doctors.isArray() || doctors.isEmpty()) { %>
          <p class="lead">No doctors were returned.</p>
        <% } else { %>
          <ul class="doctor-list">
            <% for (JsonNode item : doctors) { %>
              <li>
                <a href="<%= ctx %>/slots.jsp?doctor_id=<%= item.path("doctor_id").asInt() %>">
                  <strong><%= PatientApi.escapeHtml(item.path("name").asText()) %></strong>
                  <%= PatientApi.escapeHtml(item.path("specialty").asText()) %>
                  · Room <%= PatientApi.escapeHtml(item.path("room").asText()) %>
                </a>
              </li>
            <% } %>
          </ul>
        <% } %>
      <% } %>

      <% if (slots != null) { %>
        <% if (!slots.isArray() || slots.isEmpty()) { %>
          <p class="lead">No available slots<%= date.isEmpty() ? "" : " on " + PatientApi.escapeHtml(date) %>.</p>
        <% } else { %>
          <ul class="slot-grid">
            <% for (JsonNode slot : slots) { %>
              <li>
                <span class="time"><%= PatientApi.escapeHtml(slot.path("start_time").asText()) %></span>
                <span class="day"><%= PatientApi.escapeHtml(slot.path("slot_date").asText()) %></span>
              </li>
            <% } %>
          </ul>
        <% } %>
        <p class="switch"><a href="<%= ctx %>/slots.jsp">All doctors</a></p>
      <% } %>
    </div>
  </main>

</div>
</body>
</html>
