import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle, ArrowLeft, ArrowRight, Camera, CameraOff, Check, CheckCircle2, Cloud, CloudOff, Eye, Lightbulb, Loader2,
  Maximize, Mic, MicOff, ShieldAlert, Square, Timer, Volume2, Video, X,
} from 'lucide-react';
import { Button, ErrorState, Loading, useConfirm } from '../../components/ui.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api } from '../../lib/api.js';
import { mmss } from '../../lib/format.js';
import { useTitle } from '../../lib/hooks.js';
import { domainMeta } from '../../lib/domains.js';

const SR = typeof window !== 'undefined' ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
const synth = typeof window !== 'undefined' ? window.speechSynthesis : null;

function TimerRing({ remaining, total }) {
  const r = 22, c = 2 * Math.PI * r;
  const pct = Math.max(0, remaining) / total;
  const color = remaining <= 15 ? '#fb7185' : remaining <= 45 ? '#fbbf24' : '#8b8bff';
  return (
    <div className="timer-ring" title="Time left for this question">
      <svg width="52" height="52"><circle cx="26" cy="26" r={r} fill="none" stroke="rgba(255,255,255,.1)" strokeWidth="4" />
        <circle cx="26" cy="26" r={r} fill="none" stroke={color} strokeWidth="4" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - pct)}
          style={{ transition: 'stroke-dashoffset 1s linear, stroke .3s' }} /></svg>
      <span style={{ color }}>{mmss(remaining)}</span>
    </div>
  );
}

export default function InterviewRoom() {
  const { id } = useParams();
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  useTitle('Interview room');

  const [load, setLoad] = useState({ loading: true, error: null });
  const [, setVersion] = useState(0);
  const rerender = useCallback(() => setVersion((v) => v + 1), []);
  // Mutable interview state lives in a ref so timers and browser callbacks always see current values.
  const S = useRef(null);
  const textRef = useRef(null);
  const videoRef = useRef(null);
  const media = useRef({ stream: null, recorder: null, chunks: [], rec: null, listening: false, base: '' });

  const [ui, setUi] = useState({ started: false, hint: false, warn: null, terminated: false, speaking: false, listening: false,
    cam: 'idle', camOn: true, micOn: true, recording: false, save: 'saved', fullscreen: false });
  const setU = (patch) => setUi((u) => ({ ...u, ...patch }));

  /* ---------------------------------------------------------------- load */
  useEffect(() => {
    let alive = true;
    api.get(`/api/interviews/${id}/session`).then((d) => {
      if (!alive) return;
      const n = d.questions.length;
      const first = d.questions.findIndex((q) => !q.answer.trim());
      S.current = {
        interview: d.interview, questions: d.questions, cfg: d.config, i: first === -1 ? 0 : first,
        answers: d.questions.map((q) => q.answer), conf: d.questions.map((q) => q.self_confidence ?? 5),
        remaining: Array(n).fill(d.config.seconds_per_question), spent: Array(n).fill(0), dirty: Array(n).fill(false),
        warnings: d.interview.warnings, finishing: false, navigating: false, started: false, lastWarn: 0,
      };
      setLoad({ loading: false, error: null });
    }).catch((err) => {
      if (!alive) return;
      if (err.status === 409) { toast('That interview is already finished.', 'info'); navigate(`/app/results/${id}`, { replace: true }); return; }
      setLoad({ loading: false, error: err });
    });
    return () => { alive = false; };
  }, [id, navigate, toast]);

  const isVideo = S.current?.interview.mode === 'video';

  /* ---------------------------------------------------------------- saving */
  const save = useCallback(async (idx, video) => {
    const s = S.current;
    const fd = new FormData();
    fd.append('question_id', s.questions[idx].id);
    fd.append('answer_text', s.answers[idx]);
    fd.append('time_taken', s.spent[idx]);
    if (s.interview.mode === 'video') fd.append('self_confidence', s.conf[idx]);
    if (video) fd.append('video', video, 'answer.webm');
    setU({ save: 'saving' });
    try {
      await api.post(`/api/interviews/${id}/answer`, fd);
      s.dirty[idx] = false;
      setU({ save: 'saved' });
    } catch (err) {
      setU({ save: err.status === 0 ? 'offline' : 'error' });
    }
  }, [id]);

  /* ---------------------------------------------------------------- speech */
  const stopSpeaking = () => { if (synth) synth.cancel(); setU({ speaking: false }); };
  const speak = useCallback((text) => {
    if (!synth) return;
    synth.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 0.98;
    u.onstart = () => setU({ speaking: true });
    u.onend = u.onerror = () => setU({ speaking: false });
    synth.speak(u);
  }, []);

  const stopListening = useCallback(() => {
    const m = media.current;
    if (!m.listening) return;
    m.listening = false;
    try { m.rec.stop(); } catch { /* already stopped */ }
    setU({ listening: false });
  }, []);

  const startListening = () => {
    const m = media.current;
    if (!SR || m.listening) return;
    stopSpeaking();
    const s = S.current;
    m.rec = new SR();
    m.rec.lang = 'en-US';
    m.rec.continuous = true;
    m.rec.interimResults = true;
    m.base = s.answers[s.i] ? s.answers[s.i].replace(/\s*$/, ' ') : '';
    m.rec.onresult = (e) => {
      let fin = '', interim = '';
      for (let k = e.resultIndex; k < e.results.length; k++) {
        if (e.results[k].isFinal) fin += e.results[k][0].transcript; else interim += e.results[k][0].transcript;
      }
      if (fin) m.base += `${fin.trim()}. `;
      setAnswer(m.base + interim);
    };
    m.rec.onend = () => { if (m.listening) { try { m.rec.start(); } catch { m.listening = false; setU({ listening: false }); } } };
    m.rec.onerror = (e) => { if (e.error === 'not-allowed') { m.listening = false; setU({ listening: false }); toast('Microphone permission was denied.', 'bad'); } };
    try { m.rec.start(); m.listening = true; setU({ listening: true }); } catch { /* ignore */ }
  };

  /* ---------------------------------------------------------------- camera & recording */
  const startCamera = async () => {
    if (!navigator.mediaDevices?.getUserMedia) { setU({ cam: 'unsupported' }); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: true });
      media.current.stream = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setU({ cam: 'on', camOn: true, micOn: true });
    } catch {
      setU({ cam: 'denied' });
    }
  };
  const stopCamera = () => media.current.stream?.getTracks().forEach((t) => t.stop());
  const toggleTrack = (kind) => {
    const stream = media.current.stream;
    if (!stream) return;
    const tracks = kind === 'video' ? stream.getVideoTracks() : stream.getAudioTracks();
    const on = !tracks[0]?.enabled;
    tracks.forEach((t) => { t.enabled = on; });
    setU(kind === 'video' ? { camOn: on } : { micOn: on });
  };
  const startRecording = useCallback(() => {
    const m = media.current;
    if (!m.stream || !window.MediaRecorder) return;
    try {
      const type = MediaRecorder.isTypeSupported('video/webm;codecs=vp8,opus') ? 'video/webm;codecs=vp8,opus' : 'video/webm';
      m.chunks = [];
      m.recorder = new MediaRecorder(m.stream, { mimeType: type, videoBitsPerSecond: 600000 });
      m.recorder.ondataavailable = (e) => { if (e.data?.size) m.chunks.push(e.data); };
      m.recorder.start(1000);
      setU({ recording: true });
    } catch { m.recorder = null; }
  }, []);
  const stopRecording = useCallback(() => new Promise((resolve) => {
    const m = media.current;
    if (!m.recorder || m.recorder.state === 'inactive') { resolve(null); return; }
    m.recorder.onstop = () => {
      const blob = m.chunks.length ? new Blob(m.chunks, { type: 'video/webm' }) : null;
      m.recorder = null;
      setU({ recording: false });
      resolve(blob && blob.size > 2000 ? blob : null);
    };
    m.recorder.stop();
  }), []);

  /* ---------------------------------------------------------------- navigation */
  const onShown = useCallback(() => {
    const s = S.current;
    textRef.current?.focus({ preventScroll: true });
    if (s.interview.mode === 'video') { speak(s.questions[s.i].text); startRecording(); }
  }, [speak, startRecording]);

  const leaveCurrent = useCallback(async () => {
    const s = S.current;
    stopListening();
    if (synth) synth.cancel();
    const idx = s.i;
    const blob = await stopRecording();
    if (s.dirty[idx] || blob) await save(idx, blob);
  }, [save, stopListening, stopRecording]);

  const go = useCallback(async (idx) => {
    const s = S.current;
    if (idx < 0 || idx >= s.questions.length || idx === s.i || s.finishing || s.navigating) return;
    s.navigating = true;
    try {
      await leaveCurrent();
      s.i = idx;
      setU({ hint: false });
      rerender();
      onShown();
    } finally { s.navigating = false; }
  }, [leaveCurrent, onShown, rerender]);

  const finish = useCallback(async (forced) => {
    const s = S.current;
    if (s.finishing) return;
    if (!forced) {
      const empty = s.answers.filter((a) => !a.trim()).length;
      const ok = await confirm({
        title: 'Submit your interview?',
        body: empty ? `${empty} question${empty > 1 ? 's are' : ' is'} unanswered and will score 0. You can’t change answers after submitting.` : 'Your answers will be evaluated and you’ll get your scorecard. You can’t change answers after submitting.',
        confirm: 'Submit interview',
      });
      if (!ok) return;
    }
    s.dirty[s.i] = true;
    s.finishing = true;
    rerender();
    await leaveCurrent();
    try {
      await api.post(`/api/interviews/${id}/submit`);
    } catch (err) {
      s.finishing = false;
      rerender();
      toast(err.message, 'bad');
      return;
    }
    stopCamera();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    navigate(`/app/submitted/${id}`, { replace: true });
  }, [confirm, id, leaveCurrent, navigate, rerender, toast]);

  /* ---------------------------------------------------------------- timer */
  useEffect(() => {
    if (!ui.started) return undefined;
    const t = setInterval(() => {
      const s = S.current;
      if (s.finishing || s.navigating) return;
      s.remaining[s.i] -= 1;
      s.spent[s.i] += 1;
      if (s.remaining[s.i] <= 0) {
        s.remaining[s.i] = 0;
        const next = s.remaining.findIndex((r, k) => k > s.i && r > 0);
        if (next !== -1) go(next);
        else if (s.remaining.every((r) => r <= 0)) finish(true);
      }
      rerender();
    }, 1000);
    return () => clearInterval(t);
  }, [ui.started, go, finish, rerender]);

  // periodic autosave
  useEffect(() => {
    if (!ui.started) return undefined;
    const t = setInterval(() => { const s = S.current; if (!s.finishing && s.dirty[s.i]) save(s.i); }, 20000);
    return () => clearInterval(t);
  }, [ui.started, save]);

  /* ---------------------------------------------------------------- proctoring */
  const requestFs = () => { if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {}); };
  const warn = useCallback(async (reason) => {
    const s = S.current;
    if (!s?.started || s.finishing) return;
    const now = Date.now();
    if (now - s.lastWarn < 3000) return; // blur + hidden + fullscreen exit count once
    s.lastWarn = now;
    try {
      const r = await api.post(`/api/interviews/${id}/warning`);
      s.warnings = r.warnings;
      if (r.terminate) { setU({ terminated: true }); setTimeout(() => finish(true), 2500); }
      else setU({ warn: reason });
    } catch { /* offline: ignore */ }
  }, [finish, id]);

  useEffect(() => {
    if (!ui.started) return undefined;
    const onVis = () => document.hidden && warn('You switched tabs or minimised the window.');
    const onFs = () => { const on = !!document.fullscreenElement; setU({ fullscreen: on }); if (!on) warn('You left fullscreen mode.'); };
    const onUnload = (e) => { if (!S.current.finishing) { e.preventDefault(); e.returnValue = ''; } };
    document.addEventListener('visibilitychange', onVis);
    document.addEventListener('fullscreenchange', onFs);
    window.addEventListener('beforeunload', onUnload);
    return () => {
      document.removeEventListener('visibilitychange', onVis);
      document.removeEventListener('fullscreenchange', onFs);
      window.removeEventListener('beforeunload', onUnload);
    };
  }, [ui.started, warn]);

  // clean up media on unmount
  useEffect(() => () => { stopCamera(); if (synth) synth.cancel(); try { media.current.rec?.stop(); } catch { /* noop */ } }, []);

  /* ---------------------------------------------------------------- keyboard */
  useEffect(() => {
    if (!ui.started) return undefined;
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        const s = S.current;
        if (s.i < s.questions.length - 1) go(s.i + 1); else finish(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [ui.started, go, finish]);

  if (load.loading) return <div className="room"><Loading /></div>;
  if (load.error) return <div className="room" style={{ display: 'grid', placeItems: 'center' }}><div className="card card-pad"><ErrorState error={load.error} /></div></div>;

  const s = S.current;
  const q = s.questions[s.i];
  const n = s.questions.length;
  const answer = s.answers[s.i];
  const words = answer.trim() ? answer.trim().split(/\s+/).length : 0;
  const answeredCount = s.answers.filter((a) => a.trim()).length;
  const M = domainMeta(s.interview.category);
  const maxW = s.cfg.max_warnings;

  function setAnswer(v) {
    const st = S.current;
    st.answers[st.i] = v;
    st.dirty[st.i] = true;
    setU({ save: 'unsaved' });
    rerender();
  }

  const begin = async () => {
    requestFs();
    s.started = true;
    setU({ started: true, fullscreen: !!document.fullscreenElement });
    if (isVideo) await startCamera();
    onShown();
  };

  const exit = async () => {
    const ok = await confirm({ title: 'Leave the interview room?', body: 'Your answers are saved. You can resume this interview from your dashboard, but leaving counts as a warning while the session is running.', confirm: 'Leave', danger: true });
    if (!ok) return;
    s.finishing = true; // stop warnings / unload prompt
    await leaveCurrent();
    stopCamera();
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    navigate('/app');
  };

  const saveIcon = { saved: <><Cloud /> All changes saved</>, saving: <><Loader2 className="spin" /> Saving…</>, unsaved: <><Cloud /> Unsaved changes</>,
    offline: <><CloudOff /> Offline — will retry</>, error: <><CloudOff /> Couldn’t save</> }[ui.save];

  const questionPanel = (
    <div className="glass glass-pad">
      <div className="row between">
        <span className="q-label">Question {s.i + 1} of {n}</span>
        <div className="row-sm">
          <Button size="sm" variant="glass" icon={Volume2} onClick={() => (ui.speaking ? stopSpeaking() : speak(q.text))} disabled={!synth}>{ui.speaking ? 'Stop' : isVideo ? 'Repeat' : 'Read aloud'}</Button>
          <Button size="sm" variant="glass" icon={Lightbulb} onClick={() => setU({ hint: !ui.hint })}>Hint</Button>
        </div>
      </div>
      <p className="q-big">{q.text}</p>
      {ui.hint && <div className="hint-card"><Lightbulb />{q.hint || 'No hint for this question — think about definitions, an example and why it matters.'}</div>}
    </div>
  );

  const composer = (
    <div className="glass glass-pad composer">
      <div className="row between" style={{ marginBottom: 12 }}>
        <span className="label" style={{ color: '#c9cce0' }}>Your answer</span>
        <span className="save-state">{saveIcon}</span>
      </div>
      <textarea ref={textRef} value={answer} onChange={(e) => setAnswer(e.target.value)} disabled={!ui.started || s.finishing}
        placeholder={isVideo ? 'Click “Answer by voice” and speak, or type here…' : 'Type your answer here…  (Ctrl/⌘ + Enter for the next question)'}
        onPaste={(e) => { e.preventDefault(); toast('Pasting is disabled during the interview.', 'info'); }} aria-label="Your answer" />
      {isVideo && (
        <div style={{ marginTop: 14 }}>
          <div className="row between small" style={{ color: '#b4b8d1' }}><span>How confident do you feel about this answer?</span><b style={{ color: '#fff' }}>{s.conf[s.i]}/10</b></div>
          <input type="range" className="range" min="0" max="10" value={s.conf[s.i]} aria-label="Self-rated confidence"
            onChange={(e) => { s.conf[s.i] = +e.target.value; s.dirty[s.i] = true; rerender(); }} />
        </div>
      )}
      <div className="composer-bar">
        <TimerRing remaining={s.remaining[s.i]} total={s.cfg.seconds_per_question} />
        <Button variant={ui.listening ? 'danger' : 'glass'} icon={ui.listening ? Square : Mic} onClick={() => (ui.listening ? stopListening() : startListening())}
          disabled={!SR || !ui.started} title={SR ? '' : 'Voice input needs Chrome or Edge'}>
          {ui.listening ? 'Stop listening' : 'Answer by voice'}
        </Button>
        <div className="grow" />
        <span className="small" style={{ color: '#8a8fae' }}>{words} words</span>
      </div>
    </div>
  );

  return (
    <div className="room">
      <header className="room-top">
        <button className="icon-btn" onClick={exit} aria-label="Leave interview" title="Leave interview"><X size={18} /></button>
        <span className={`kpi-icon tone-${M.tone}`} style={{ width: 36, height: 36 }}><M.icon size={18} /></span>
        <div className="meta"><b>{s.interview.category}</b><span>{s.interview.difficulty} · {isVideo ? 'Video' : 'Text'} interview</span></div>
        <div className="grow" />
        <span className="room-pill"><CheckCircle2 />{answeredCount}/{n} answered</span>
        <span className={`room-pill ${ui.fullscreen ? 'good' : ''}`}><Maximize />{ui.fullscreen ? 'Fullscreen' : 'Windowed'}</span>
        <span className={`room-pill ${s.warnings >= maxW - 1 ? 'bad' : s.warnings ? 'warn' : ''}`}><ShieldAlert />Warnings {s.warnings}/{maxW}</span>
      </header>
      <div className="room-progress"><i style={{ width: `${((s.i + 1) / n) * 100}%` }} /></div>

      <div className="room-body">
        {isVideo ? (
          <>
            <div className="stack">
              <div className="orb-stage">
                <div className={`orb ${ui.speaking ? 'speaking' : ui.listening ? 'listening' : ''}`} />
                <div className="orb-caption">
                  <span className="room-pill">AI Interviewer</span>
                  <span className={`room-pill ${ui.speaking ? '' : ui.listening ? 'good' : ''}`}>{ui.speaking ? 'Asking…' : ui.listening ? 'Listening…' : 'Ready'}</span>
                </div>
              </div>
              {questionPanel}
            </div>
            <div className="stack">
              <div className="cam">
                <video ref={videoRef} autoPlay muted playsInline style={{ visibility: ui.cam === 'on' && ui.camOn ? 'visible' : 'hidden' }} />
                {ui.cam !== 'on' && (
                  <div className="cam-off"><div><CameraOff size={28} style={{ marginBottom: 8 }} /><div>
                    {ui.cam === 'denied' ? 'Camera/microphone permission was denied. You can still answer by typing; video won’t be recorded.'
                      : ui.cam === 'unsupported' ? 'Camera isn’t available in this browser. You can still answer by typing.' : 'Your camera starts when the interview begins.'}
                  </div></div></div>
                )}
                {ui.cam === 'on' && !ui.camOn && <div className="cam-off"><div><CameraOff size={28} /><div>Camera paused</div></div></div>}
                <div className="cam-tag row-sm">
                  <span className="room-pill">You</span>
                  {ui.recording && <span className="room-pill bad"><span className="rec">REC</span></span>}
                </div>
                {ui.cam === 'on' && (
                  <div className="row-sm" style={{ position: 'absolute', bottom: 12, left: '50%', transform: 'translateX(-50%)' }}>
                    <Button size="sm" variant="glass" className={ui.camOn ? 'on' : 'off'} icon={ui.camOn ? Camera : CameraOff} onClick={() => toggleTrack('video')}>{ui.camOn ? 'Camera' : 'Camera off'}</Button>
                    <Button size="sm" variant="glass" className={ui.micOn ? 'on' : 'off'} icon={ui.micOn ? Mic : MicOff} onClick={() => toggleTrack('audio')}>{ui.micOn ? 'Mic' : 'Mic off'}</Button>
                  </div>
                )}
              </div>
              {composer}
            </div>
          </>
        ) : (
          <>{questionPanel}{composer}</>
        )}
      </div>

      <footer className="room-foot">
        <div className="stepper" aria-label="Jump to question">
          {s.questions.map((qq, k) => (
            <button key={qq.id} type="button" className={[s.answers[k].trim() && 'done', k === s.i && 'current'].filter(Boolean).join(' ')}
              onClick={() => go(k)} aria-label={`Question ${k + 1}`}>{k + 1}</button>
          ))}
        </div>
        <div className="grow" />
        <Button variant="glass" icon={ArrowLeft} onClick={() => go(s.i - 1)} disabled={s.i === 0 || s.finishing}>Previous</Button>
        {s.i < n - 1 && <Button variant="primary" iconRight={ArrowRight} onClick={() => go(s.i + 1)} disabled={s.finishing}>Next</Button>}
        <Button variant="success" icon={Check} onClick={() => finish(false)} loading={s.finishing}>Finish & submit</Button>
      </footer>

      {!ui.started && (
        <div className="overlay">
          <div className="overlay-card stack">
            <div className="row"><span className={`kpi-icon tone-${M.tone}`} style={{ width: 44, height: 44 }}><M.icon size={22} /></span>
              <div><div className="small" style={{ color: '#8a8fae' }}>{s.interview.difficulty} · {isVideo ? 'Video' : 'Text'} interview</div><h2>{s.interview.category}</h2></div></div>
            <div className="stack-sm" style={{ marginTop: 6 }}>
              <div className="rule"><span className="ico"><Timer /></span><div><b style={{ color: '#fff' }}>{n} questions · {Math.round(s.cfg.seconds_per_question / 60)} min each.</b> The next question opens when time runs out.</div></div>
              <div className="rule"><span className="ico"><Maximize /></span><div>The session runs in <b style={{ color: '#fff' }}>fullscreen</b>. Switching tabs or leaving fullscreen is a warning — {maxW} warnings submit automatically.</div></div>
              {isVideo
                ? <div className="rule"><span className="ico"><Video /></span><div>Allow <b style={{ color: '#fff' }}>camera and microphone</b> access. The AI interviewer reads each question aloud and each answer is recorded.</div></div>
                : <div className="rule"><span className="ico"><Mic /></span><div>Type your answers, or use <b style={{ color: '#fff' }}>Answer by voice</b> to dictate (Chrome/Edge).</div></div>}
              <div className="rule"><span className="ico"><Eye /></span><div>Answers save automatically. Pasting is disabled.</div></div>
            </div>
            {s.warnings > 0 && <div className="room-pill warn" style={{ alignSelf: 'flex-start' }}><AlertTriangle />{s.warnings} warning{s.warnings > 1 ? 's' : ''} so far</div>}
            <Button variant="primary" size="lg" block onClick={begin}>{answeredCount ? 'Resume interview' : 'Begin interview'}</Button>
            <Button variant="glass" block to="/app">Not now</Button>
          </div>
        </div>
      )}

      {ui.warn && !ui.terminated && (
        <div className="overlay" role="alertdialog" aria-labelledby="warn-title">
          <div className="overlay-card stack" style={{ textAlign: 'center', alignItems: 'center' }}>
            <span className="kpi-icon tone-warn" style={{ width: 56, height: 56, borderRadius: 16 }}><AlertTriangle size={28} /></span>
            <h2 id="warn-title">Warning {s.warnings} of {maxW}</h2>
            <p style={{ color: '#b4b8d1' }}>{ui.warn} At {maxW} warnings your interview is submitted automatically.</p>
            <Button variant="primary" block onClick={() => { setU({ warn: null }); requestFs(); textRef.current?.focus(); }}>Return to interview</Button>
          </div>
        </div>
      )}
      {ui.terminated && (
        <div className="overlay">
          <div className="overlay-card stack" style={{ textAlign: 'center', alignItems: 'center' }}>
            <span className="kpi-icon tone-bad" style={{ width: 56, height: 56, borderRadius: 16 }}><ShieldAlert size={28} /></span>
            <h2>Interview ended</h2>
            <p style={{ color: '#b4b8d1' }}>You reached {maxW} warnings, so your answers are being submitted now.</p>
            <Loader2 className="spin" />
          </div>
        </div>
      )}
    </div>
  );
}
