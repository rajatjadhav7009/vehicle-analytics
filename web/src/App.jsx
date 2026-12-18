import { useEffect, useRef, useState } from "react";
import Hls from "hls.js";

const STREAM = `http://${location.hostname}:8888/annotated/index.m3u8`;

// Live video with the boxes already drawn by DeepStream
function Player() {
  const ref = useRef(null);
  useEffect(() => {
    const video = ref.current;
    if (!Hls.isSupported()) {
      video.src = STREAM; // Safari plays HLS by itself
      return;
    }
    let hls, timer;
    const start = () => {
      hls = new Hls();
      hls.on(Hls.Events.ERROR, (_e, data) => {
        if (data.fatal) {           // stream not ready yet: try again
          hls.destroy();
          timer = setTimeout(start, 3000);
        }
      });
      hls.loadSource(STREAM);
      hls.attachMedia(video);
    };
    start();
    return () => { clearTimeout(timer); hls.destroy(); };
  }, []);
  return <video ref={ref} autoPlay muted playsInline controls />;
}

export default function App() {
  const [summary, setSummary] = useState({ total: 0, colors: [], history: [] });
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let timer, stopped = false;
    const get = async (url) => {
      const r = await fetch(url);
      if (!r.ok) throw new Error(r.status);
      return r.json();
    };
    const load = async () => {
      try {
        const [s, e] = await Promise.all([get("/api/summary"), get("/api/events?limit=15")]);
        setSummary(s);
        setEvents(e);
        setError("");
      } catch {
        setError("Cannot reach the API. Showing the last data received.");
      }
      if (!stopped) timer = setTimeout(load, 2000); // ask again in 2 seconds
    };
    load();
    return () => { stopped = true; clearTimeout(timer); };
  }, []);

  const peak = Math.max(1, ...summary.history.map((h) => h.count));

  return (
    <main>
      <h1>Vehicle Analytics</h1>
      {error && <p className="error">{error}</p>}
      <Player />

      <section className="cards">
        <div className="card"><span>Total vehicles</span><b>{summary.total}</b></div>
        {summary.colors.map((c) => (
          <div className="card" key={c.color}>
            <span><i style={{ background: c.color }} />{c.color}</span><b>{c.count}</b>
          </div>
        ))}
      </section>

      <h2>Vehicles per minute (last 30 minutes)</h2>
      <div className="bars">
        {summary.history.map((h) => (
          <div key={h.minute} style={{ height: `${(h.count / peak) * 100}%` }}
               title={`${new Date(h.minute).toLocaleTimeString()}: ${h.count}`} />
        ))}
      </div>

      <h2>Latest events</h2>
      <div className="table">
        <table>
          <thead><tr><th>Time</th><th>Vehicle ID</th><th>Type</th><th>Colour</th><th>Direction</th></tr></thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id}>
                <td>{new Date(e.crossed_at).toLocaleString()}</td>
                <td>{e.vehicle_id}</td><td>{e.vehicle_type}</td>
                <td>{e.color}</td><td>{e.direction}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </main>
  );
}
