#!/usr/bin/env python3
"""Make the review sheet: one offline HTML page where a domain expert reads the sampled conversations one by one,
marks each pass or fail, and writes one line on the first thing that went wrong. Standard library only.

The page works without a network (it can't send anything anywhere: its content security policy blocks it),
keeps work in the browser as the expert goes, and saves a labels file to hand back to Claude.

Usage:
  python review_sheet.py sample.json                 saves <export>-review-sheet-<date>-<time>.html next to it
  python review_sheet.py sample.json -o review.html  exactly this name
  python review_sheet.py sample.json --suggest suggestions.json --brand <pack> --reviewer "Support lead"

Images (an AI that makes pictures): a line "[image] <file, link or data: URI>" in a turn, as sample_traces.py writes it,
or a line that is only an image file name, is shown as the picture. Local files are put inside the sheet, so it still
works offline (look in --images, then next to the sample). A web link can't be shown offline: the sheet shows the link.

suggestions.json (optional) holds Claude's draft per conversation: {"tr-0001": {"verdict": "fail", "note": "..."}}.
The sheet shows a draft only as a suggestion the expert can take with one click; it never fills it in on its own.
"""
import argparse
import base64
import mimetypes
import re
import datetime as dt
import hashlib
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme as T  # noqa: E402
import versioning as V  # noqa: E402


def _json_for_script(obj):
    """JSON that is safe inside a <script> element, whatever the trace text holds."""
    s = json.dumps(obj, ensure_ascii=False)
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


CSS = r"""
* { box-sizing: border-box; }
body { margin: 0; background: var(--surface); color: var(--text); font: 400 16px/1.55 var(--font-body); -webkit-font-smoothing: antialiased; }
button, input, textarea { font: inherit; color: inherit; }
.bar { position: sticky; top: 0; z-index: 2; background: var(--bg); border-bottom: 1px solid var(--border); }
.bar-in { max-width: 1180px; margin: 0 auto; padding: 12px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 20px; }
.bar h1 { font: 600 18px/1.2 var(--font-heading); color: var(--primary); margin: 0; }
.count { font-size: 14px; color: var(--muted); font-variant-numeric: tabular-nums; }
.count b { color: var(--text); }
.grow { flex: 1; }
.who { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--muted); }
.who input { width: 170px; padding: 6px 10px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--bg); }
.btn { padding: 8px 14px; border-radius: 999px; border: 1px solid var(--border); background: var(--bg); cursor: pointer; font-weight: 600; font-size: 14px; color: var(--primary); }
.btn:hover { border-color: var(--primary); }
.btn:active { opacity: .8; }
.btn.main { background: var(--primary); color: var(--bg); border-color: var(--primary); }
.btn:focus-visible, .v:focus-visible, .dot:focus-visible, textarea:focus-visible, input:focus-visible, summary:focus-visible { outline: 2px solid var(--accent-ink); outline-offset: 2px; }
.dots { max-width: 1180px; margin: 0 auto; padding: 0 24px 10px; display: flex; flex-wrap: wrap; gap: 4px; }
.dot { width: 14px; height: 14px; border-radius: 3px; border: 1px solid var(--border); background: var(--bg); padding: 0; cursor: pointer; }
.dot.pass { background: #146C43; border-color: #146C43; }
.dot.fail { background: #A61B1B; border-color: #A61B1B; }
.dot.skip { background: var(--border); }
.dot.here { box-shadow: 0 0 0 2px var(--bg), 0 0 0 4px var(--primary); }
main { max-width: 1180px; margin: 0 auto; padding: 24px; display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 24px; align-items: start; }
.how { grid-column: 1 / -1; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 12px 16px; font-size: 15px; }
.how summary { cursor: pointer; font-weight: 600; }
.how ol { margin: 8px 0 0; padding-left: 20px; }
.how li { margin-bottom: 4px; }
.convo { background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 20px 24px; min-height: 300px; }
.meta { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: var(--muted); margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid var(--border); }
.meta b { color: var(--text); font-weight: 600; }
.turn { margin: 0 0 14px; max-width: 80ch; }
.role { display: block; font-size: 12px; font-weight: 600; color: var(--muted); text-transform: capitalize; margin-bottom: 2px; }
.pic { display: block; max-width: 100%; max-height: 70vh; margin-top: 8px; border-radius: 6px; background: repeating-conic-gradient(#eee 0 25%, #fff 0 50%) 0 0 / 16px 16px; }
.only-pics .pic:first-child { margin-top: 0; }
.piclink { display: block; margin-top: 8px; }
.msg { white-space: pre-wrap; overflow-wrap: anywhere; padding: 10px 14px; border-radius: var(--radius); background: var(--surface); }
.turn.assistant .msg { background: color-mix(in srgb, var(--primary) 7%, var(--bg)); border: 1px solid color-mix(in srgb, var(--primary) 18%, var(--border)); }
.side { position: sticky; top: 108px; background: var(--bg); border: 1px solid var(--border); border-radius: var(--radius); padding: 20px; display: flex; flex-direction: column; gap: 14px; }
.side h2 { margin: 0; font: 600 15px/1.3 var(--font-body); }
.verdicts { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }
.v { padding: 12px 8px; border-radius: var(--radius); border: 1px solid var(--border); background: var(--bg); cursor: pointer; font-weight: 600; }
.v small { display: block; font-weight: 400; font-size: 12px; color: var(--muted); }
.v:hover { border-color: var(--primary); }
.v[aria-pressed="true"].pass { background: #E8F4EE; border-color: #146C43; color: #146C43; }
.v[aria-pressed="true"].fail { background: #FBEAEA; border-color: #A61B1B; color: #A61B1B; }
.v[aria-pressed="true"].skip { background: var(--surface); border-color: var(--muted); }
label.lbl { font-size: 14px; font-weight: 600; display: block; margin-bottom: 4px; }
.hint { font-size: 13px; color: var(--muted); margin: 4px 0 0; }
textarea { width: 100%; min-height: 96px; padding: 10px 12px; border: 1px solid var(--border); border-radius: var(--radius); background: var(--bg); resize: vertical; }
.sugg { border: 1px dashed var(--border); border-radius: var(--radius); padding: 10px 12px; font-size: 14px; }
.sugg p { margin: 2px 0 8px; }
.sugg .src { font-size: 12px; color: var(--muted); }
.nav { display: flex; gap: 8px; justify-content: space-between; }
.keys { font-size: 12px; color: var(--muted); }
kbd { font: 600 11px/1 var(--font-body); border: 1px solid var(--border); border-radius: 4px; padding: 2px 5px; background: var(--surface); }
.done { grid-column: 1 / -1; background: #E8F4EE; border: 1px solid #146C43; color: #0E4D30; border-radius: var(--radius); padding: 12px 16px; }
.done[hidden] { display: none; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
@media (max-width: 860px) {
  main { grid-template-columns: minmax(0, 1fr); padding: 16px; }
  .side { position: static; }
  .bar { position: static; }
  .bar-in { padding: 10px 16px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
"""

JS = r"""
(function () {
  var DATA = JSON.parse(document.getElementById('data').textContent);
  var convs = DATA.conversations, sugg = DATA.suggestions || {};
  var KEY = 'ship-ai-or-not-review:' + DATA.key;
  var state = { reviewer: DATA.reviewer || '', labels: {}, at: 0 };
  try { var saved = JSON.parse(localStorage.getItem(KEY) || 'null'); if (saved && saved.labels) state = saved; } catch (e) {}
  var $ = function (id) { return document.getElementById(id); };

  function stamp(d) {   // local date and time, so files sort by name in the order they were saved
    var p = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + '-' + p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
  function lab(id) { return state.labels[id] || (state.labels[id] = { verdict: '', note: '', from_suggestion: false }); }

  function drawDots() {
    var box = $('dots'); box.textContent = '';
    convs.forEach(function (c, i) {
      var b = document.createElement('button');
      var l = state.labels[c.id];
      b.className = 'dot' + (l && l.verdict ? ' ' + l.verdict : '') + (i === state.at ? ' here' : '');
      b.type = 'button';
      b.setAttribute('aria-label', 'Conversation ' + (i + 1) + (l && l.verdict ? ', ' + l.verdict : ', not marked'));
      b.onclick = function () { go(i); };
      box.appendChild(b);
    });
    var marked = 0, failed = 0;
    convs.forEach(function (c) { var l = state.labels[c.id]; if (l && l.verdict) { marked++; if (l.verdict === 'fail') failed++; } });
    $('count').innerHTML = '';
    var t = document.createElement('span');
    t.innerHTML = '<b></b> of ' + convs.length + ' marked, <b></b> failed';
    t.querySelectorAll('b')[0].textContent = marked;
    t.querySelectorAll('b')[1].textContent = failed;
    $('count').appendChild(t);
    $('done').hidden = marked < convs.length;
  }

  function draw() {
    var c = convs[state.at], l = lab(c.id);
    $('pos').textContent = 'Conversation ' + (state.at + 1) + ' of ' + convs.length;
    $('cid').textContent = c.id;
    $('why').textContent = c.why === 'random' ? 'Picked at random' : 'Picked because: ' + c.why.replace(/^flagged: /, '');
    var box = $('turns'); box.textContent = '';
    c.turns.forEach(function (t) {
      var d = document.createElement('div');
      var role = String(t.role || '').toLowerCase();
      d.className = 'turn ' + (role === 'assistant' || role === 'ai' || role === 'bot' ? 'assistant' : 'user');
      var r = document.createElement('span'); r.className = 'role'; r.textContent = t.role;
      var m = document.createElement('div'); m.className = 'msg'; m.textContent = t.content;
      if (!t.content) m.className += ' only-pics';
      (t.images || []).forEach(function (im) {
        if (im.src) { var img = document.createElement('img'); img.className = 'pic'; img.src = im.src; img.alt = im.name || 'Image'; m.appendChild(img); }
        else if (im.href) { var a = document.createElement('a'); a.href = im.href; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'piclink';
          a.textContent = 'Open the image (a web link, so it is not inside this sheet)'; m.appendChild(a); }
      });
      d.appendChild(r); d.appendChild(m); box.appendChild(d);
    });
    ['pass', 'fail', 'skip'].forEach(function (v) { $('v-' + v).setAttribute('aria-pressed', l.verdict === v ? 'true' : 'false'); });
    $('note').value = l.note || '';
    var s = sugg[c.id];
    $('sugg').hidden = !s;
    if (s) { $('sugg-text').textContent = (s.verdict ? s.verdict.toUpperCase() + ': ' : '') + (s.note || ''); }
    drawDots();
  }

  function go(i) {
    if (i < 0 || i >= convs.length) return;
    if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
    state.at = i; save(); draw(); window.scrollTo(0, 0);
  }
  function mark(v) {
    var l = lab(convs[state.at].id);
    l.verdict = v; save(); draw();
    if (v === 'fail' && !l.note) { $('note').focus(); } else if (v !== 'fail') { go(state.at + 1); }
  }

  $('v-pass').onclick = function () { mark('pass'); };
  $('v-fail').onclick = function () { mark('fail'); };
  $('v-skip').onclick = function () { mark('skip'); };
  $('prev').onclick = function () { go(state.at - 1); };
  $('next').onclick = function () { go(state.at + 1); };
  $('note').oninput = function () { var l = lab(convs[state.at].id); l.note = this.value; l.from_suggestion = false; save(); };
  $('use').onclick = function () {
    var s = sugg[convs[state.at].id]; if (!s) return;
    var l = lab(convs[state.at].id);
    l.note = s.note || ''; if (s.verdict) l.verdict = s.verdict; l.from_suggestion = true; save(); draw();
  };
  $('reviewer').value = state.reviewer;
  $('reviewer').oninput = function () { state.reviewer = this.value; save(); };

  document.addEventListener('keydown', function (ev) {
    var typing = ev.target && (ev.target.tagName === 'TEXTAREA' || ev.target.tagName === 'INPUT');
    if (typing) { if (ev.key === 'Enter' && (ev.metaKey || ev.ctrlKey)) { ev.preventDefault(); go(state.at + 1); } return; }
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    var k = ev.key.toLowerCase();
    if (['p', 'f', 's', 'n', 'j', 'k', 'arrowright', 'arrowleft'].indexOf(k) >= 0) ev.preventDefault();
    if (k === 'p') mark('pass');
    else if (k === 'f') mark('fail');
    else if (k === 's') mark('skip');
    else if (k === 'arrowright' || k === 'j') go(state.at + 1);
    else if (k === 'arrowleft' || k === 'k') go(state.at - 1);
    else if (k === 'n') $('note').focus();
  });

  $('save').onclick = function () {
    var out = { kind: 'ship-ai-or-not labels', source: DATA.source, key: DATA.key, reviewer: state.reviewer,
                saved: new Date().toISOString(), conversations: convs.length, labels: [] };
    convs.forEach(function (c, i) {
      var l = state.labels[c.id];
      out.labels.push({ id: c.id, position: i + 1, why: c.why, verdict: (l && l.verdict) || '', note: (l && l.note) || '',
                        from_suggestion: !!(l && l.from_suggestion) });
    });
    var blob = new Blob([JSON.stringify(out, null, 1)], { type: 'application/json' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = DATA.name + '-labels-' + stamp(new Date()) + '.json';
    document.body.appendChild(a); a.click(); a.remove();
  };
  $('load').onchange = function () {
    var f = this.files && this.files[0]; if (!f) return;
    var r = new FileReader();
    r.onload = function () {
      try {
        var d = JSON.parse(r.result);
        (d.labels || []).forEach(function (l) { if (l.id) state.labels[l.id] = { verdict: l.verdict || '', note: l.note || '', from_suggestion: !!l.from_suggestion }; });
        if (d.reviewer) state.reviewer = d.reviewer;
        $('reviewer').value = state.reviewer; save(); draw();
      } catch (e) { alert('That file is not a labels file from this sheet.'); }
    };
    r.readAsText(f);
  };
  if (Object.keys(state.labels).some(function (id) { return state.labels[id].verdict; })) $('how').open = false;
  draw();
})();
"""


def base_name(sample):
    """The start of the sheet's and the labels' file names: the export the conversations came from."""
    return V.slug(os.path.splitext(str(sample.get("source") or "conversations"))[0])


IMAGE_LINE = re.compile(r"^\s*(?:\[image\]\s*)?(data:image/[\w.+-]+;base64,[\w+/=]+|\S+\.(?:png|jpe?g|webp|gif)(?:\?\S*)?)\s*$", re.I)
MAX_IMAGE = 8 * 1024 * 1024


def with_images(turn, folders, notes):
    """Split a turn's image lines off its text: data URIs and local files become pictures inside the sheet, web links stay links."""
    text, images = [], []
    for line in str(turn.get("content") or "").split("\n"):
        m = IMAGE_LINE.match(line)
        if not m:
            text.append(line)
            continue
        ref = m.group(1)
        if ref.startswith("data:"):
            images.append({"src": ref})
        elif re.match(r"https?://", ref, re.I):
            images.append({"href": ref})
        else:
            path = next((p for p in [ref] + [os.path.join(f, ref) for f in folders] + [os.path.join(f, os.path.basename(ref)) for f in folders]
                         if os.path.isfile(p)), None)
            if not path:
                notes.append(f"image not found: {ref}")
                text.append(line)
            elif os.path.getsize(path) > MAX_IMAGE:
                notes.append(f"image over 8 MB left out: {ref}")
                text.append(line)
            else:
                kind = mimetypes.guess_type(path)[0] or "image/png"
                with open(path, "rb") as fh:
                    images.append({"src": f"data:{kind};base64," + base64.b64encode(fh.read()).decode("ascii"), "name": os.path.basename(path)})
    out = {"role": turn.get("role"), "content": "\n".join(text).strip()}
    if images:
        out["images"] = images
    return out


def build(sample, suggestions=None, reviewer="", theme=None, folders=(), notes=None):
    theme = theme or T.default()
    convs = sample.get("conversations") or []
    key = hashlib.sha1(("|".join(c.get("id", "") for c in convs) + str(sample.get("source"))).encode("utf-8")).hexdigest()[:12]
    data = {"source": sample.get("source"), "name": base_name(sample), "key": key, "reviewer": reviewer,
            "conversations": [{"id": c.get("id"), "why": c.get("why", "random"),
                               "turns": [with_images(t, folders, notes if notes is not None else []) for t in c.get("turns", [])]} for c in convs],
            "suggestions": suggestions or {}}
    vars_css = ":root{" + "".join(f"--{k}:{v};" for k, v in theme["vars"].items()) + "}"
    title = f"Review: {sample.get('source') or 'conversations'}"
    e = html.escape
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'none'; form-action 'none'">
<meta name="generator" content="ship-ai-or-not">
<title>{e(title)}</title>
<style>{T.font_faces(theme)}
{vars_css}
{CSS}</style>
</head>
<body>
<header class="bar">
  <div class="bar-in">
    <h1>Read and mark: {e(str(len(convs)))} conversations</h1>
    <span class="count" id="count" aria-live="polite"></span>
    <span class="grow"></span>
    <label class="who">Your name <input id="reviewer" autocomplete="name" placeholder="Who is reviewing"></label>
    <label class="btn" for="load">Load labels<input type="file" id="load" accept=".json,application/json" class="sr"></label>
    <button type="button" class="btn main" id="save">Save labels</button>
  </div>
  <nav class="dots" id="dots" aria-label="Conversations"></nav>
</header>
<main>
  <details class="how" id="how" open>
    <summary>How to review (2 minutes to read)</summary>
    <ol>
      <li>Read the whole conversation as the customer would.</li>
      <li><b>Pass</b> if a good agent on your team would be happy with every answer. <b>Fail</b> if anything is wrong, risky or unhelpful. <b>Skip</b> only if you can't judge it.</li>
      <li>For a fail, write one line on the <b>first</b> thing that went wrong, in plain words: what happened, not a category. For example: "Says 60 days to return; our policy is 30."</li>
      <li>Your work stays in this browser as you go. Press <b>Save labels</b> at the end (or any time) and send the downloaded file back. If you save more than once, send the latest: the date and time are in its name.</li>
    </ol>
  </details>
  <div class="done" id="done" hidden role="status">All conversations are marked. Press <b>Save labels</b> and send the file back.</div>
  <article class="convo" aria-labelledby="pos">
    <div class="meta"><b id="pos"></b><span id="cid"></span><span id="why"></span></div>
    <div id="turns"></div>
  </article>
  <aside class="side" aria-label="Your verdict">
    <h2>Your verdict</h2>
    <div class="verdicts">
      <button type="button" class="v pass" id="v-pass" aria-pressed="false">Pass<small>P</small></button>
      <button type="button" class="v fail" id="v-fail" aria-pressed="false">Fail<small>F</small></button>
      <button type="button" class="v skip" id="v-skip" aria-pressed="false">Skip<small>S</small></button>
    </div>
    <div>
      <label class="lbl" for="note">What went wrong first?</label>
      <textarea id="note" placeholder="One line, in plain words"></textarea>
      <p class="hint">Also fine on a pass, if something is worth noting.</p>
    </div>
    <div class="sugg" id="sugg" hidden>
      <span class="src">Claude's suggestion, yours to accept or ignore</span>
      <p id="sugg-text"></p>
      <button type="button" class="btn" id="use">Use this</button>
    </div>
    <div class="nav">
      <button type="button" class="btn" id="prev">Previous</button>
      <button type="button" class="btn" id="next">Next</button>
    </div>
    <p class="keys"><kbd>P</kbd> pass <kbd>F</kbd> fail <kbd>S</kbd> skip <kbd>N</kbd> note <kbd>&larr;</kbd> <kbd>&rarr;</kbd> move. In the note, <kbd>Ctrl</kbd>+<kbd>Enter</kbd> goes to the next one.</p>
  </aside>
</main>
<script type="application/json" id="data">{_json_for_script(data)}</script>
<script>{JS}</script>
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sample", help="sample.json from sample_traces.py")
    ap.add_argument("-o", "--out", help="exact file name (default: a dated name next to the sample)")
    ap.add_argument("--suggest", help="Claude's draft labels: {id: {verdict, note}}")
    ap.add_argument("--reviewer", default="", help="the expert's name, filled in on the sheet")
    ap.add_argument("--brand", help="a brand-system pack, for the sheet's colours")
    ap.add_argument("--images", help="a folder with the image files the conversations name (default: next to the sample)")
    a = ap.parse_args(argv)
    with open(a.sample, encoding="utf-8") as fh:
        sample = json.load(fh)
    sugg = None
    if a.suggest:
        with open(a.suggest, encoding="utf-8") as fh:
            sugg = json.load(fh)
    th = T.resolve(brand=a.brand) if a.brand else T.default()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.sample)),
                                f"{base_name(sample)}-review-sheet-{dt.datetime.now():%Y-%m-%d-%H%M%S}.html")
    with open(out, "w", encoding="utf-8") as fh:
        notes = []
        folders = [f for f in (a.images, os.path.dirname(os.path.abspath(a.sample))) if f]
        fh.write(build(sample, sugg, a.reviewer, th, folders, notes))
    print(f"Wrote {out}: {len(sample.get('conversations') or [])} conversations"
          + (f", {len(sugg)} suggestions" if sugg else ""))
    for n in sorted(set(notes)):
        print("  image note:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
