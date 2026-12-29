import com.cburch.logisim.circuit.*;
import com.cburch.logisim.comp.Component;
import com.cburch.logisim.data.*;
import com.cburch.logisim.file.*;
import com.cburch.logisim.instance.*;
import com.cburch.logisim.proj.Project;
import com.cburch.logisim.std.memory.*;
import com.cburch.logisim.std.wiring.Pin;
import com.sun.net.httpserver.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * Runs the real DNA_Detector.circ inside Logisim-evolution's own simulator (no window) and serves the
 * scanner website. For every scan it sets PATIENT, presses Start, ticks CLK and records the named wires
 * of Detector_Core once per clock. It only listens on this computer (127.0.0.1).
 *
 *   java -cp "logisim-evolution-all.jar;bridge.jar" LogisimBridge circuit.circ webFolder [port]
 *   java -cp ...                                    LogisimBridge --batch circuit.circ < jobs > traces
 */
public class LogisimBridge {
  static final String[] SIGNALS = {
    "S", "ADDR", "BASE_REF", "BASE_1", "BASE_2", "TRIP_REF", "TRIP_1", "TRIP_2", "ATG", "M1", "M0", "N",
    "ST2", "ST1", "ST0", "CLR", "SEARCH", "SHIFT", "READ", "STOP_FOUND", "SHOW", "LOAD", "INC", "REC", "E",
    "CLASS1", "CLASS2", "NS1", "NS2", "FIRST1", "COUNT1", "WORST1", "HARM1", "DONE1", "TERM1",
    "FIRST2", "COUNT2", "WORST2", "HARM2", "DONE2", "TERM2", "NORMAL", "CARRIER", "AFFECTED"};
  static final String BASES = "ACGT";
  static final int SEQ_LEN = 165, MAX_CLOCKS = 400;

  final File circ;

  LogisimBridge(File circ) { this.circ = circ; }

  static String label(Component c) {
    Object v = c.getAttributeSet().getValue(StdAttr.LABEL);
    return v == null ? "" : v.toString();
  }

  /** One full run on a freshly loaded circuit. c1/c2 are optional DNA strings written to the patient's ROM slot. */
  synchronized String run(int patient, String c1, String c2) throws Exception {
    LogisimFile file = new Loader(null).openLogisimFile(circ);
    Project project = new Project(file);
    Circuit main = file.getMainCircuit();
    CircuitState top = new CircuitState(project, main);
    Propagator prop = top.getPropagator();

    Component start = null, pin = null, chip = null;
    for (Component k : main.getNonWires()) {
      String n = k.getFactory().getName();
      if (n.equals("Button") && label(k).equals("Start")) start = k;
      if (n.equals("Pin") && label(k).equals("PATIENT")) pin = k;
      if (n.equals("Detector_Core")) chip = k;
    }
    if (start == null || pin == null || chip == null) throw new IOException("This is not the DNA_Detector circuit");
    SubcircuitFactory core = (SubcircuitFactory) chip.getFactory();

    Map<String, Location> wires = new HashMap<>();
    List<Component> patientRoms = new ArrayList<>();
    for (Component k : core.getSubcircuit().getNonWires()) {
      String n = k.getFactory().getName();
      if (n.equals("Tunnel")) wires.putIfAbsent(label(k), k.getLocation());
      if (n.equals("ROM") && k.getAttributeSet().getValue(Mem.ADDR_ATTR).getWidth() == 11) patientRoms.add(k);
    }
    // The two patient ROMs carry no name in the file: copy 1 is drawn above copy 2.
    patientRoms.sort(Comparator.comparingInt(k -> k.getLocation().getY()));
    if (patientRoms.size() != 2) throw new IOException("Expected 2 patient DNA ROMs, found " + patientRoms.size());
    for (int copy = 0; c1 != null && copy < 2; copy++) {
      MemContents mem = patientRoms.get(copy).getAttributeSet().getValue(Rom.CONTENTS_ATTR);
      String seq = copy == 0 ? c1 : c2;
      for (int i = 0; i < seq.length(); i++) mem.set(patient * 256L + i, BASES.indexOf(seq.charAt(i)));
    }

    Pin.FACTORY.setValue(top.getInstanceState(pin), Value.createKnown(BitWidth.create(3), patient));
    top.markComponentAsDirty(pin);
    prop.propagate();
    CircuitState inside = core.getSubstate(top, chip);

    press(top, start, true);
    StringBuilder out = new StringBuilder("[");
    for (int clock = 0; ; clock++) {
      out.append(clock == 0 ? "[" : ",[");
      for (int i = 0; i < SIGNALS.length; i++) {
        Value v = inside.getValue(wires.get(SIGNALS[i]));
        if (!v.isFullyDefined()) throw new IOException("Wire " + SIGNALS[i] + " is undefined at clock " + clock);
        if (i > 0) out.append(',');
        out.append(v.toLongValue());
      }
      out.append(']');
      if (inside.getValue(wires.get("SHOW")).toLongValue() == 1) break;
      if (clock >= MAX_CLOCKS) throw new IOException("The circuit never reached REPORT");
      for (int half = 0; half < 2; half++) { prop.toggleClocks(); prop.propagate(); }
      if (clock == 0) press(top, start, false);
    }
    return out.append(']').toString();
  }

  static void press(CircuitState st, Component button, boolean down) {
    st.getInstanceState(button).setData(new InstanceDataSingleton(down ? Value.TRUE : Value.FALSE));
    st.markComponentAsDirty(button);
    st.getPropagator().propagate();
  }

  /** "patient" or "patient c1 c2" */
  String job(String line) throws Exception {
    String[] p = line.trim().split("\\s+");
    if (!p[0].matches("[0-7]") || (p.length != 1 && p.length != 3)) throw new IllegalArgumentException("Bad request");
    for (int i = 1; i < p.length; i++)
      if (!p[i].matches("[ACGT]{" + SEQ_LEN + "}")) throw new IllegalArgumentException("DNA must be " + SEQ_LEN + " letters of A, C, G, T");
    return run(Integer.parseInt(p[0]), p.length == 3 ? p[1] : null, p.length == 3 ? p[2] : null);
  }

  static final Map<String, String> TYPES = Map.of("html", "text/html; charset=utf-8", "js", "text/javascript; charset=utf-8",
      "css", "text/css; charset=utf-8", "json", "application/json", "woff2", "font/woff2", "png", "image/png");

  static void send(HttpExchange x, int code, String type, byte[] body) throws IOException {
    x.getResponseHeaders().set("Content-Type", type);
    x.getResponseHeaders().set("Cache-Control", "no-store");
    x.sendResponseHeaders(code, body.length == 0 ? -1 : body.length);
    if (body.length > 0) x.getResponseBody().write(body);
    x.close();
  }

  static void open(String url) {
    String os = System.getProperty("os.name").toLowerCase();
    String[] cmd = os.contains("win") ? new String[] {"rundll32", "url.dll,FileProtocolHandler", url} : new String[] {os.contains("mac") ? "open" : "xdg-open", url};
    try { new ProcessBuilder(cmd).start(); } catch (IOException e) { System.out.println("  Open the address above in your browser."); }
  }

  static byte[] utf(String s) { return s.getBytes(StandardCharsets.UTF_8); }
  static String quote(String s) { return '"' + s.replace("\\", "\\\\").replace("\"", "\\\"").replaceAll("[\\r\\n]+", " ") + '"'; }

  public static void main(String[] a) throws Exception {
    System.setProperty("java.awt.headless", "true");
    if (a.length == 2 && a[0].equals("--batch")) {
      LogisimBridge b = new LogisimBridge(new File(a[1]));
      BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
      for (String l; (l = in.readLine()) != null; ) System.out.println("TRACE " + b.job(l));
      System.exit(0);
    }
    if (a.length < 2) { System.err.println("Usage: LogisimBridge circuit.circ webFolder [port]"); System.exit(2); }
    LogisimBridge bridge = new LogisimBridge(new File(a[0]));
    Path web = Paths.get(a[1]).toRealPath();
    int port = a.length > 2 ? Integer.parseInt(a[2]) : 8086;
    bridge.run(0, null, null);   // fail now, not in front of the evaluator

    HttpServer server = null;
    for (int last = port + 10; server == null; port++) {
      try { server = HttpServer.create(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), port), 0); break; }
      catch (BindException e) { if (port == last) throw e; }   // busy: try the next port
    }
    String version = String.valueOf(new File(LogisimFile.class.getProtectionDomain().getCodeSource().getLocation().toURI()).getName())
        .replaceAll("^logisim-evolution-|-all\\.jar$|\\.jar$", "");
    server.createContext("/api/health", x ->
        send(x, 200, "application/json", utf("{\"engine\":\"logisim\",\"version\":" + quote(version) + ",\"file\":" + quote(bridge.circ.getName()) + "}")));
    server.createContext("/api/run", x -> {
      try {
        if (!x.getRequestMethod().equals("POST")) { send(x, 405, "text/plain", utf("POST only")); return; }
        long t0 = System.nanoTime();
        String trace = bridge.job(new String(x.getRequestBody().readNBytes(1000), StandardCharsets.UTF_8));
        send(x, 200, "application/json", utf("{\"ms\":" + (System.nanoTime() - t0) / 1000000 + ",\"trace\":" + trace + "}"));
      } catch (Exception e) { send(x, 400, "application/json", utf("{\"error\":" + quote(String.valueOf(e.getMessage())) + "}")); }
    });
    server.createContext("/", x -> {
      String p = x.getRequestURI().getPath();
      Path f = web.resolve(p.equals("/") ? "index.html" : p.substring(1)).normalize();
      if (!f.startsWith(web) || !Files.isRegularFile(f)) { send(x, 404, "text/plain", utf("Not found")); return; }
      String n = f.getFileName().toString();
      send(x, 200, TYPES.getOrDefault(n.substring(n.lastIndexOf('.') + 1), "application/octet-stream"), Files.readAllBytes(f));
    });
    server.start();
    System.out.println("\n  Logisim " + version + " loaded " + bridge.circ.getName() + "\n  Open  http://localhost:" + port
        + "\n  Keep this window open during the demo. Ctrl+C stops it.\n");
    if (a.length > 3 && a[3].equals("--open")) open("http://localhost:" + port);
  }
}
