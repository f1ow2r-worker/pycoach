/* PyCoach 前端逻辑（M2：编辑器 + 运行 + AI 助教） */
(function () {
  'use strict';

  var state = {
    monaco: null,
    editor: null,
    mode: 'learn',
    file: null,
    dirty: false,
    course: [],
    files: [],
    activeStep: null,
    lastOpenStep: null,
    saveTimer: null,
    running: false,
    suppress: false,
    lastError: null,
    projects: [],
    activeProject: null,
    segments: [],
    currentSegment: null,
    hintLevel: 1,
    recording: false,
    mediaRecorder: null,
    audioChunks: [],
    ai: {
      hasKey: false,
      busy: false,
      messages: [],
      tokens: 0,
      node: null
    }
  };

  function $(id) { return document.getElementById(id); }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  function inline(text) {
    var html = esc(text || '');
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    html = html.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
    return html.split(/\n{2,}/).map(function (part) {
      return '<p>' + part.replace(/\n/g, '<br>') + '</p>';
    }).join('');
  }

  function api(url, options) {
    var opts = Object.assign({
      headers: { 'Content-Type': 'application/json' }
    }, options || {});
    return fetch(url, opts).then(function (res) {
      return res.text().then(function (text) {
        var data = null;
        try { data = text ? JSON.parse(text) : null; } catch (e) { data = { error: text }; }
        if (!res.ok) { throw new Error((data && data.error) || ('请求失败 ' + res.status)); }
        return data;
      });
    });
  }

  /* ---------------- 编辑器 ---------------- */

  function defineTheme(monaco) {
    monaco.editor.defineTheme('pycoach-dark', {
      base: 'vs-dark',
      inherit: true,
      rules: [
        { token: 'comment', foreground: '5f6a7b', fontStyle: 'italic' },
        { token: 'keyword', foreground: '7f9cff' },
        { token: 'string', foreground: '9ad3a0' },
        { token: 'number', foreground: 'e8b04b' },
        { token: 'type', foreground: '6fd0d8' },
        { token: 'function', foreground: 'c9a3f5' },
        { token: 'identifier', foreground: 'dde3ec' },
        { token: 'delimiter', foreground: '8b97a8' }
      ],
      colors: {
        'editor.background': '#0d1016',
        'editor.foreground': '#dde3ec',
        'editorLineNumber.foreground': '#39424f',
        'editorLineNumber.activeForeground': '#93a0b2',
        'editor.lineHighlightBackground': '#141922',
        'editor.selectionBackground': '#264069',
        'editor.inactiveSelectionBackground': '#1d2c44',
        'editorCursor.foreground': '#5b9dff',
        'editorIndentGuide.background1': '#1b212b',
        'editorIndentGuide.activeBackground1': '#2c3442',
        'editorGutter.background': '#0d1016',
        'editorWidget.background': '#151922',
        'editorWidget.border': '#232936',
        'editorSuggestWidget.background': '#151922',
        'editorSuggestWidget.selectedBackground': '#1f2836',
        'editorBracketMatch.background': '#1d2c44',
        'editorBracketMatch.border': '#2f4468'
      }
    });
  }

  function createEditor(monaco) {
    var editor = monaco.editor.create($('editor'), {
      value: '',
      language: 'python',
      theme: 'pycoach-dark',
      fontSize: 14,
      lineHeight: 22,
      fontFamily: '"JetBrains Mono", "Cascadia Code", Consolas, monospace',
      minimap: { enabled: false },
      scrollBeyondLastLine: false,
      automaticLayout: true,
      padding: { top: 14, bottom: 24 },
      renderLineHighlight: 'all',
      smoothScrolling: true,
      cursorBlinking: 'smooth',
      cursorSmoothCaretAnimation: 'on',
      roundedSelection: false,
      tabSize: 4,
      insertSpaces: true,
      detectIndentation: false,
      autoIndent: 'full',
      formatOnType: true,
      guides: { indentation: true, bracketPairs: false },
      scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10, useShadows: false },
      overviewRulerLanes: 0,
      hideCursorInOverviewRuler: true,
      fixedOverflowWidgets: true,
      wordWrap: 'off'
    });

    editor.onDidChangeModelContent(function () {
      if (state.suppress) { return; }
      state.dirty = true;
      updateDot();
      if (state.saveTimer) { clearTimeout(state.saveTimer); }
      state.saveTimer = setTimeout(function () { saveCurrent(); }, 900);
    });

    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, run);

    editor.onDidChangeCursorPosition(function (ev) {
      if (state.mode !== 'project' || !state.segments.length) { return; }
      var line = ev.position.lineNumber;
      var found = null;
      for (var i = 0; i < state.segments.length; i += 1) {
        var seg = state.segments[i];
        if (line >= seg.start && line <= seg.end) { found = seg; break; }
      }
      // 第一段标记之前的那几行（import、开头注释）算作第一段
      if (!found && state.segments.length && line < state.segments[0].start) {
        found = state.segments[0];
      }
      if (found && (!state.currentSegment || state.currentSegment.num !== found.num)) {
        state.currentSegment = found;
        showProjectBar(found);
        renderSidebar();
      }
    });

    state.editor = editor;
  }

  function updateDot() {
    var dot = $('save-dot');
    dot.className = 'dot ' + (state.dirty ? 'dirty' : (state.file ? 'saved' : ''));
    dot.title = state.dirty ? '有改动还没保存' : '已保存';
  }

  /* ---------------- 文件 ---------------- */

  function refreshFiles() {
    return api('/api/files').then(function (data) {
      state.files = data.files || [];
      return state.files;
    });
  }

  function openFile(path) {
    return api('/api/file?path=' + encodeURIComponent(path)).then(function (data) {
      state.file = { path: data.path, name: data.path.split('/').pop() };
      if (state.mode === 'project' && state.activeProject && data.path !== state.activeProject.path) {
        state.activeProject = null;
        state.segments = [];
        state.currentSegment = null;
        $('lesson-bar').hidden = true;
      }
      state.suppress = true;
      state.editor.setValue(data.content);
      state.suppress = false;
      if (state.segDecorations && state.segDecorations.length) {
        state.editor.deltaDecorations(state.segDecorations, []);
        state.segDecorations = [];
      }
      state.dirty = false;
      updateDot();
      $('file-name').textContent = data.path;
      localStorage.setItem('pycoach.last', data.path);
      clearOutput();
      renderSidebar();
      state.editor.setPosition({ lineNumber: 1, column: 1 });
      state.editor.focus();
    }).catch(function (err) {
      setMeta('打开失败：' + err.message, 'err');
    });
  }

  function saveCurrent() {
    if (!state.file) { return Promise.resolve(); }
    return api('/api/file', {
      method: 'POST',
      body: JSON.stringify({ path: state.file.path, content: state.editor.getValue() })
    }).then(function () {
      state.dirty = false;
      updateDot();
    }).catch(function (err) {
      setMeta('保存失败：' + err.message, 'err');
    });
  }

  function newFile() {
    var name = window.prompt('新文件名（不用写 .py，会自动放到「自由练习」里）：', '练习');
    if (!name) { return; }
    var safe = name.replace(/[\\/:*?"<>|]/g, '').trim();
    if (!safe) { return; }
    var path = '自由练习/' + safe + '.py';
    api('/api/file/new', {
      method: 'POST',
      body: JSON.stringify({ path: path, content: '# ' + safe + '\n\n' })
    }).then(function () {
      return refreshFiles();
    }).then(function () {
      return openFile(path);
    }).catch(function (err) {
      window.alert(err.message);
    });
  }

  function deleteFile(path) {
    if (!window.confirm('删掉 ' + path + ' ？删了就找不回来了。')) { return; }
    api('/api/file/delete', {
      method: 'POST',
      body: JSON.stringify({ path: path })
    }).then(function () {
      if (state.file && state.file.path === path) {
        state.file = null;
        state.suppress = true;
        state.editor.setValue('');
        state.suppress = false;
        $('file-name').textContent = '未选择文件';
        updateDot();
      }
      return refreshFiles();
    }).then(function () {
      renderSidebar();
    }).catch(function (err) {
      window.alert(err.message);
    });
  }

  /* ---------------- 侧栏 ---------------- */

  function renderSidebar() {
    var body = $('sidebar-body');
    body.innerHTML = '';
    if (state.mode === 'learn') {
      renderCourse(body);
    } else if (state.mode === 'project') {
      renderProjectList(body);
    } else {
      renderFileList(body);
    }
    var titles = { learn: '课程', project: '项目库', free: '我的文件' };
    $('sidebar-title').textContent = titles[state.mode] || '文件';
  }

  function renderProjectList(body) {
    state.projects.forEach(function (project) {
      var card = document.createElement('div');
      var active = state.activeProject && state.activeProject.id === project.id;
      card.className = 'proj-card' + (active ? ' active' : '');
      card.innerHTML =
        '<div class="pc-title">' + esc(project.title) +
          '<span class="pc-level">' + esc(project.level) + '</span></div>' +
        '<div class="pc-tag">' + esc(project.tagline) + '</div>';
      card.onclick = function () { openProject(project.id); };
      body.appendChild(card);

      if (active && state.segments.length) {
        state.segments.forEach(function (seg) {
          var row = document.createElement('div');
          row.className = 'seg-row' +
            (state.currentSegment && state.currentSegment.num === seg.num ? ' active' : '');
          row.innerHTML = '<span class="seg-num">' + seg.num + '</span>' +
            '<span class="seg-title">' + esc(seg.title) + '</span>';
          row.onclick = function (ev) {
            ev.stopPropagation();
            jumpToSegment(seg);
          };
          body.appendChild(row);
        });
        var hint = document.createElement('div');
        hint.className = 'seg-hint';
        hint.textContent = '点哪一段，编辑器就跳到哪一段';
        body.appendChild(hint);
      }
    });

    if (!state.projects.length) {
      var empty = document.createElement('div');
      empty.className = 'group-label';
      empty.textContent = '项目还在准备中';
      body.appendChild(empty);
    }
  }

  function openProject(projectId) {
    api('/api/project/open', {
      method: 'POST',
      body: JSON.stringify({ id: projectId })
    }).then(function (data) {
      state.activeProject = data;
      state.segments = data.segments || [];
      state.currentSegment = state.segments[0] || null;
      return refreshFiles().then(function () { return openFile(data.path); });
    }).then(function () {
      renderSidebar();
      if (state.currentSegment) { showProjectBar(state.currentSegment); }
    }).catch(function (err) {
      window.alert(err.message);
    });
  }

  function jumpToSegment(seg) {
    state.currentSegment = seg;
    state.editor.setPosition({ lineNumber: seg.start, column: 1 });
    state.segDecorations = state.editor.deltaDecorations(state.segDecorations || [], [{
      range: new state.monaco.Range(seg.start, 1, seg.end, 1),
      options: { isWholeLine: true, className: 'seg-highlight' }
    }]);
    state.editor.revealLineNearTop(seg.start);
    showProjectBar(seg);
    renderSidebar();
    state.editor.focus();
  }

  function showProjectBar(seg) {
    var bar = $('lesson-bar');
    bar.hidden = false;
    bar.innerHTML = '<b>第 ' + seg.num + ' 段 · ' + esc(seg.title) + '</b>' +
      '<span class="goal" title="' + esc(seg.note || '') + '">' + esc(seg.note || '') + '</span>' +
      '<button class="bar-ask" data-ask-seg="1">问 AI 这段</button>';
    var ask = bar.querySelector('[data-ask-seg]');
    if (ask) {
      ask.onclick = function () {
        askAI('请解释这一段代码在干什么，用我能听懂的话，并且告诉我如果我删掉它会怎样：\n' +
          (state.editor.getModel().getValueInRange(
            new state.monaco.Range(seg.start, 1, seg.end, 1)) || '').slice(0, 1200));
      };
    }
  }

  function renderCourse(body) {
    state.course.forEach(function (proj) {
      var box = document.createElement('div');
      box.className = 'proj';
      var title = document.createElement('div');
      title.className = 'proj-title';
      title.innerHTML = '<span class="proj-name">' + esc(proj.title) +
        '<span class="proj-sub">' + esc(proj.subtitle || '') + '</span></span>' +
        '<button class="reset-btn" title="把这一课的文件恢复成初始模板">↺</button>';
      title.querySelector('.reset-btn').onclick = function (ev) {
        ev.stopPropagation();
        resetProject(proj);
      };
      box.appendChild(title);

      proj.steps.forEach(function (step, index) {
        var row = document.createElement('div');
        row.className = 'step' + (state.activeStep === step.id ? ' active' : '');
        row.innerHTML = '<span class="idx">' + String(index + 1).padStart(2, '0') + '</span>' +
                        '<span class="txt">' + esc(step.title) + '</span>';
        row.title = step.goal || '';
        row.onclick = function () { openStep(step); };
        box.appendChild(row);
      });
      body.appendChild(box);
    });
  }

  function resetProject(proj) {
    var ok = window.confirm(
      '把「' + proj.title + '」的所有文件恢复成初始模板？\n\n' +
      '你自己写的内容会没有。其它项目不受影响。'
    );
    if (!ok) { return; }

    var current = state.file ? state.file.path : null;
    api('/api/course/reset', {
      method: 'POST',
      body: JSON.stringify({ project_id: proj.id })
    }).then(function (data) {
      return refreshFiles().then(function () { return data; });
    }).then(function (data) {
      var done = function () {
        setMeta('已把「' + proj.title + '」恢复到初始状态', 'ok');
      };
      if (current && current.indexOf('课程/') === 0) {
        return openFile(current).then(done);
      }
      renderSidebar();
      done();
      return null;
    }).catch(function (err) {
      window.alert(err.message);
    });
  }

  function renderFileList(body) {
    if (!state.expanded) { state.expanded = {}; }

    var groups = {};
    state.files.forEach(function (file) {
      var parts = file.path.split('/');
      var top = parts.length > 1 ? parts[0] : '自由练习';
      var sub = parts.length > 2 ? parts.slice(1, -1).join('/') : '';
      groups[top] = groups[top] || { files: [], subs: {} };
      if (sub) {
        (groups[top].subs[sub] = groups[top].subs[sub] || []).push(file);
      } else {
        groups[top].files.push(file);
      }
    });

    var order = ['自由练习', '课程', '项目'];
    var names = Object.keys(groups).sort(function (a, b) {
      var ia = order.indexOf(a), ib = order.indexOf(b);
      if (ia === -1) { ia = 99; }
      if (ib === -1) { ib = 99; }
      return ia - ib || a.localeCompare(b);
    });

    function fileRow(file, indent) {
      var row = document.createElement('div');
      row.className = 'file-row' + (state.file && state.file.path === file.path ? ' active' : '');
      row.style.paddingLeft = (8 + indent) + 'px';
      row.innerHTML = '<span class="fname">' + esc(file.name) + '</span>' +
                      '<button class="del" title="删除">✕</button>';
      row.onclick = function (ev) {
        if (ev.target.classList.contains('del')) { return; }
        openFile(file.path);
      };
      row.querySelector('.del').onclick = function (ev) {
        ev.stopPropagation();
        deleteFile(file.path);
      };
      return row;
    }

    names.forEach(function (name) {
      var group = groups[name];
      var subKeys = Object.keys(group.subs).sort();
      var total = group.files.length;
      subKeys.forEach(function (key) { total += group.subs[key].length; });
      var opened = state.expanded[name] === undefined ? (name === '自由练习') : state.expanded[name];

      var head = document.createElement('div');
      head.className = 'folder-row' + (opened ? ' open' : '');
      head.innerHTML = '<span class="caret">' + (opened ? '▾' : '▸') + '</span>' +
        '<span class="folder-name">' + esc(name) + '</span>' +
        '<span class="folder-count">' + total + '</span>';
      head.onclick = function () {
        state.expanded[name] = !opened;
        renderSidebar();
      };
      body.appendChild(head);

      if (!opened) { return; }

      group.files.forEach(function (file) { body.appendChild(fileRow(file, 10)); });

      subKeys.forEach(function (key) {
        var sub = document.createElement('div');
        sub.className = 'subfolder';
        sub.textContent = key;
        body.appendChild(sub);
        group.subs[key].forEach(function (file) { body.appendChild(fileRow(file, 16)); });
      });
    });

    if (!state.files.length) {
      var empty = document.createElement('div');
      empty.className = 'group-label';
      empty.textContent = '还没有文件，点上面 ＋ 新建一个';
      body.appendChild(empty);
    }
  }

  function openStep(step) {
    api('/api/course/open', {
      method: 'POST',
      body: JSON.stringify({ step_id: step.id })
    }).then(function (data) {
      state.activeStep = step.id;
      state.lastOpenStep = data.step;
      state.activeProject = null;
      state.segments = [];
      state.currentSegment = null;
      showLessonBar(data.step);
      return refreshFiles().then(function () { return openFile(data.path); });
    }).catch(function (err) {
      window.alert(err.message);
    });
  }

  function showLessonBar(step) {
    var bar = $('lesson-bar');
    bar.hidden = false;
    var labels = { 1: '给方向', 2: '给片段', 3: '给答案' };
    var chips = [1, 2, 3].map(function (level) {
      return '<button class="hint-chip' + (state.hintLevel === level ? ' on' : '') +
        '" data-hint="' + level + '">' + labels[level] + '</button>';
    }).join('');
    bar.innerHTML = '<b>' + esc(step.title) + '</b>' +
                    '<span class="goal">目标：' + esc(step.goal) + '</span>' +
                    '<span class="hint">提示：' + esc(step.hint) + '</span>' +
                    '<span class="hint-level" title="决定 AI 愿意给你多少">AI ' + chips + '</span>';
    bar.querySelectorAll('.hint-chip').forEach(function (btn) {
      btn.onclick = function () {
        state.hintLevel = parseInt(btn.dataset.hint, 10);
        showLessonBar(step);
      };
    });
  }

  /* ---------------- 运行 ---------------- */

  function run() {
    if (!state.file || state.running) { return; }
    state.running = true;
    state.runSessionId = null;

    var btn = $('btn-run');
    btn.innerHTML = '运行中…';
    btn.classList.add('running');
    btn.disabled = true;
    $('btn-stop').hidden = false;

    clearOutput();
    setMeta('启动中…');
    switchTab('result');

    saveCurrent().then(function () {
      return api('/api/run', {
        method: 'POST',
        body: JSON.stringify({
          path: state.file.path,
          content: state.editor.getValue()
        })
      });
    }).then(function (res) {
      state.runSessionId = res.session_id;
      state.pollTimer = setTimeout(pollRun, 120);
    }).catch(function (err) {
      setMeta('运行失败：' + err.message, 'err');
      finishRun();
    });
  }

  function pollRun() {
    if (!state.runSessionId) { return; }
    var sid = state.runSessionId;
    api('/api/run/' + sid).then(function (snap) {
      if (state.runSessionId !== sid) { return; }
      renderLive(snap);
      if (snap.running) {
        state.pollTimer = setTimeout(pollRun, 200);
      } else {
        renderResult(snap);
        finishRun();
      }
    }).catch(function () {
      setMeta('和运行进程失去联系了', 'err');
      finishRun();
    });
  }

  function renderLive(snap) {
    $('out-stdout').textContent = (snap.stdout || '').replace(/\r\n/g, '\n');
    $('out-stderr').textContent = (snap.stderr || '').replace(/\r\n/g, '\n');
    $('output-body').classList.remove('empty');

    var seconds = (snap.duration_ms / 1000).toFixed(1);
    var waiting = !!snap.waiting_input;
    setMeta((waiting ? '等你输入' : '运行中') + ' · ' + seconds + ' 秒');
    $('stdin').classList.toggle('waiting', waiting);
    $('stdin-row').classList.toggle('waiting', waiting);

    var body = $('output-body');
    if (body.scrollHeight - body.scrollTop - body.clientHeight < 60) {
      body.scrollTop = body.scrollHeight;
    }
  }

  function finishRun() {
    state.running = false;
    state.runSessionId = null;
    if (state.pollTimer) {
      clearTimeout(state.pollTimer);
      state.pollTimer = null;
    }
    var btn = $('btn-run');
    btn.innerHTML = '运行 <kbd>Ctrl</kbd><kbd>↵</kbd>';
    btn.classList.remove('running');
    btn.disabled = false;
    $('btn-stop').hidden = true;
    $('stdin').classList.remove('waiting');
    $('stdin-row').classList.remove('waiting');
  }

  function sendStdin() {
    var box = $('stdin');
    if (!state.running || !state.runSessionId) {
      run();
      return;
    }
    var text = box.value;
    box.value = '';
    box.focus();
    api('/api/run/' + state.runSessionId + '/input', {
      method: 'POST',
      body: JSON.stringify({ text: text })
    }).then(function (res) {
      if (!res.ok) { setMeta('程序已经不接受输入了', 'err'); }
    }).catch(function () {});
  }

  function stopRun() {
    if (!state.runSessionId) { return; }
    api('/api/run/' + state.runSessionId + '/stop', {
      method: 'POST',
      body: '{}'
    }).catch(function () {});
  }

  function setMeta(text, kind) {
    var meta = $('output-meta');
    meta.textContent = text || '';
    meta.className = 'output-meta' + (kind ? ' ' + kind : '');
  }

  function clearOutput() {
    $('out-stdout').textContent = '';
    $('out-stderr').textContent = '';
    $('diag').innerHTML = '';
    $('output-body').classList.add('empty');
    setMeta('');
    state.lastError = null;
  }

  function renderResult(res) {
    var seconds = (res.duration_ms / 1000).toFixed(2);
    var ok = res.ok === true;
    $('output-body').classList.remove('empty');
    setMeta((ok ? '运行完成' : '运行失败') + ' · ' + seconds + ' 秒', ok ? 'ok' : 'err');
    $('out-stdout').textContent = (res.stdout || '').replace(/\r\n/g, '\n');
    $('out-stderr').textContent = (res.stderr || '').replace(/\r\n/g, '\n');
    state.lastError = res.diagnosis || null;

    var diag = res.diagnosis;
    if (diag) {
      $('diag').innerHTML = diagCard(diag);
      var jump = $('diag').querySelector('[data-jump]');
      if (jump && diag.line) {
        jump.onclick = function () { gotoLine(diag.line, diag.column); };
      }
      var ask = $('diag').querySelector('[data-ask]');
      if (ask) { ask.onclick = askAboutError; }
    } else if (ok) {
      $('diag').innerHTML = '<div class="diag ok-card"><div class="diag-head">' +
        '<span class="diag-title">跑通了</span></div>' +
        '<p>程序正常结束。想让它做得更多，就接着往下写。</p></div>';
    } else {
      $('diag').innerHTML = '';
    }
    switchTab('result');
    $('output-body').scrollTop = 0;
  }

  function diagCard(diag) {
    var lineBadge = diag.line ? '<span class="diag-line">第 ' + diag.line + ' 行</span>' : '';
    var snippet = diag.snippet
      ? '<div class="diag-snippet">' + esc(diag.snippet) + '</div>'
      : '';
    var fix = diag.fix ? '<p class="fix"><b>改法：</b>' + esc(diag.fix) + '</p>' : '';
    var buttons = '<div class="diag-actions">';
    if (diag.line) {
      buttons += '<button class="diag-jump" data-jump="1">跳到第 ' + diag.line + ' 行</button>';
    }
    buttons += '<button class="diag-ask" data-ask="1">问 AI 为什么</button></div>';
    return '<div class="diag">' +
      '<div class="diag-head">' + lineBadge +
      '<span class="diag-title">' + esc(diag.title) + '</span></div>' +
      (diag.detail ? '<p>' + esc(diag.detail) + '</p>' : '') +
      snippet + fix + buttons + '</div>';
  }

  function gotoLine(line, column) {
    if (!line) { return; }
    state.editor.revealLineInCenter(line);
    state.editor.setPosition({ lineNumber: line, column: (column || 0) + 1 });
    state.editor.focus();
    var deco = state.editor.deltaDecorations([], [{
      range: new state.monaco.Range(line, 1, line, 1),
      options: { isWholeLine: true, className: 'line-flash' }
    }]);
    setTimeout(function () {
      state.editor.deltaDecorations(deco, []);
    }, 1600);
  }

  function switchTab(name) {
    document.querySelectorAll('.tab').forEach(function (tab) {
      tab.classList.toggle('active', tab.dataset.tab === name);
    });
    $('out-stdout').hidden = name !== 'result';
    $('diag').hidden = name !== 'result';
    $('out-stderr').hidden = name !== 'raw';
  }

  /* ---------------- 场景词典 ---------------- */

  var GLOSSARY = [
    { q: '同一件事重复做 N 次', a: 'for 循环',
      ex: 'for name in names:\n    print(name)', pit: '手写 10 遍；或者在循环里把累加器重置了' },
    { q: '不知道要循环几次，满足条件就停', a: 'while 循环',
      ex: 'while True:\n    guess = int(input("?"))\n    if guess == answer:\n        break',
      pit: '忘了改条件 → 死循环（会触发 5 秒超时）' },
    { q: '把一堆同类的东西放在一起', a: 'list 列表',
      ex: 'scores = [90, 85, 77]\nprint(scores[0], len(scores))',
      pit: '用 a1 / a2 / a3 这样的变量名硬撑' },
    { q: '数据有名字的字段', a: 'dict 字典',
      ex: 'person = {"name": "小明", "age": 12}\nprint(person["name"])',
      pit: '用两个平行列表，靠下标硬对，一错全错' },
    { q: '一段逻辑要用第二次', a: 'def 函数',
      ex: 'def bmi(h, w):\n    return w / (h ** 2)',
      pit: '复制粘贴，改一处忘另一处' },
    { q: '根据情况走不同分支', a: 'if / elif / else',
      ex: 'if score >= 90:\n    print("优")\nelif score >= 60:\n    print("及格")',
      pit: '写成十层嵌套；或者判断用了 = 而不是 ==' },
    { q: '拿到用户输入', a: 'input()',
      ex: 'name = input("你叫什么？")',
      pit: '忘了 input() 拿到的永远是文字，算数前要 int() / float()' },
    { q: '把变量塞进一句话里', a: 'f-string',
      ex: 'print(f"你好，{name}，明年 {age + 1} 岁")',
      pit: '用 + 拼数字，报 TypeError' },
    { q: '读一个文件', a: 'open + with',
      ex: 'with open("a.txt", encoding="utf-8") as f:\n    text = f.read()',
      pit: '忘了 encoding="utf-8"，中文变乱码' },
    { q: '程序出错但不想让它崩', a: 'try / except',
      ex: 'try:\n    n = int(input("数字："))\nexcept ValueError:\n    print("这不是数字")',
      pit: 'except 里什么都不写，错误被吞掉，更难查' },
    { q: '数字保留两位小数', a: 'f-string 的 :.2f',
      ex: 'print(f"{3.14159:.2f}")   # 3.14',
      pit: '用 round() 之后又忘了它返回的仍是浮点数' },
    { q: '让 Python 随机一点', a: 'random',
      ex: 'import random\nn = random.randint(1, 100)',
      pit: '忘了 import；或者 randint 的上下限都包含这件事' }
  ];

  function openGlossary() {
    var mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML =
      '<div class="modal">' +
        '<div class="modal-head"><h2>什么时候该用什么</h2>' +
        '<button class="icon-btn" data-close="1">✕</button></div>' +
        '<div class="modal-body">' +
          '<input class="gloss-search" id="gloss-search" placeholder="搜一下：循环 / 列表 / 输入 / 文件…" />' +
          '<div id="gloss-list"></div>' +
        '</div>' +
      '</div>';
    document.body.appendChild(mask);

    function paint(keyword) {
      var list = mask.querySelector('#gloss-list');
      var kw = (keyword || '').trim();
      list.innerHTML = GLOSSARY.filter(function (item) {
        if (!kw) { return true; }
        return (item.q + item.a + item.ex).indexOf(kw) >= 0;
      }).map(function (item) {
        return '<div class="gloss-item">' +
          '<div class="gloss-q">' + esc(item.q) + '</div>' +
          '<div class="gloss-a">→ ' + esc(item.a) + '</div>' +
          '<div class="gloss-ex">' + esc(item.ex) + '</div>' +
          '<div class="gloss-pit">容易错在：' + esc(item.pit) + '</div>' +
        '</div>';
      }).join('') || '<div class="group-label">没搜到，换个词试试</div>';
    }

    paint('');
    var search = mask.querySelector('#gloss-search');
    search.oninput = function () { paint(search.value); };
    setTimeout(function () { search.focus(); }, 30);

    mask.addEventListener('click', function (ev) {
      if (ev.target === mask || ev.target.dataset.close) { mask.remove(); }
    });
    document.addEventListener('keydown', function escClose(ev) {
      if (ev.key === 'Escape') { mask.remove(); document.removeEventListener('keydown', escClose); }
    });
  }

  /* ---------------- AI 助教 ---------------- */

  function loadSettings() {
    return Promise.all([api('/api/settings'), api('/api/health')]).then(function (res) {
      var data = res[0];
      var health = res[1] || {};
      state.ai.hasKey = !!data.api.has_key;
      state.ai.settings = data.api;
      state.build = health.build || '';
      state.version = health.version || '';
      updateAiBadge();
    });
  }

  function updateAiBadge() {
    var badge = $('ai-badge');
    if (state.ai.hasKey) {
      badge.textContent = '已连接';
      badge.className = 'badge badge-ok';
    } else {
      badge.textContent = '未配置 key';
      badge.className = 'badge';
    }
    $('btn-send').disabled = state.ai.busy;
  }

  function openSettings() {
    var current = state.ai.settings || {};
    var mask = document.createElement('div');
    mask.className = 'modal-mask';
    mask.innerHTML =
      '<div class="modal modal-sm">' +
        '<div class="modal-head"><h2>AI 设置</h2>' +
        '<button class="icon-btn" data-close="1">✕</button></div>' +
        '<div class="modal-body">' +
          '<label class="field"><span>DeepSeek API Key</span>' +
            '<input id="set-key" type="password" placeholder="' +
              (current.has_key ? '已保存 ' + esc(current.key_masked) + '，留空就不改' : 'sk-...') + '" />' +
          '</label>' +
          '<label class="field"><span>模型</span>' +
            '<input id="set-model" value="' + esc(current.model || 'deepseek-chat') + '" />' +
          '</label>' +
          '<p class="field-hint">Key 只存在你自己电脑上的 config.toml 里，不会上传。' +
          '获取地址：platform.deepseek.com → API keys。</p>' +
          '<p class="field-hint" style="margin:0 0 12px">版本 ' + esc(state.version || '?') +
            ' · 构建 ' + esc(state.build || '?') + '</p>' +
          '<div class="modal-actions">' +
            '<button class="btn btn-ghost" data-close="1">取消</button>' +
            '<button class="btn btn-primary" id="set-save">保存</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    document.body.appendChild(mask);

    mask.addEventListener('click', function (ev) {
      if (ev.target === mask || ev.target.dataset.close) { mask.remove(); }
    });

    mask.querySelector('#set-save').onclick = function () {
      var key = mask.querySelector('#set-key').value.trim();
      var model = mask.querySelector('#set-model').value.trim() || 'deepseek-chat';
      var payload = { api: { model: model } };
      if (key) { payload.api.api_key = key; }
      api('/api/settings', { method: 'POST', body: JSON.stringify(payload) })
        .then(function () {
          mask.remove();
          return loadSettings();
        })
        .then(function () {
          if (state.ai.hasKey) { $('ai-text').focus(); }
        })
        .catch(function (err) { window.alert(err.message); });
    };
    setTimeout(function () { mask.querySelector('#set-key').focus(); }, 30);
  }

  function stripProtocol(text) {
    return string(text).split('\n').filter(function (line) {
      return !/^\s*@@/.test(line) && !/^\s*WHY\s*[:：]/.test(line);
    }).join('\n').replace(/\n{3,}/g, '\n\n').trim();
  }

  function string(value) { return value == null ? '' : String(value); }

  function askAI(question) {
    var text = (question || '').trim();
    if (state.ai.busy) { return; }
    if (!state.ai.hasKey) { openSettings(); return; }
    if (!text) { return; }
    if (!state.file) { setMeta('先打开一个文件再问', 'err'); return; }

    var history = state.ai.messages.slice(-6).map(function (m) {
      return { role: m.role, content: m.historyText || m.text || '' };
    });

    var userMsg = { role: 'user', text: text, historyText: text };
    var aiMsg = { role: 'assistant', text: '', raw: '', blocks: null, streaming: true };

    state.ai.messages.push(userMsg, aiMsg);
    state.ai.busy = true;
    $('ai-text').value = '';
    updateSendState();
    renderAI();
    scrollAI();

    var stepTitle = '';
    if (state.mode === 'learn' && state.lastOpenStep) {
      stepTitle = state.lastOpenStep.title;
    } else if (state.mode === 'project' && state.activeProject) {
      stepTitle = state.activeProject.title +
        (state.currentSegment ? ' · ' + state.currentSegment.title : '');
    }

    var payload = {
      path: state.file.path,
      content: state.editor.getValue(),
      cursor: (state.editor.getPosition() || { lineNumber: 1 }).lineNumber,
      mode: state.mode,
      step_title: stepTitle,
      hint_level: state.mode === 'learn' ? state.hintLevel : 3,
      message: text,
      history: history,
      last_error: state.lastError || null
    };

    fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (res) {
      if (!res.ok) { throw new Error('连接失败（' + res.status + '）'); }
      if (!res.body) { throw new Error('浏览器不支持流式读取'); }
      var reader = res.body.getReader();
      var decoder = new TextDecoder();
      var buffer = '';

      function pump() {
        return reader.read().then(function (chunk) {
          if (chunk.done) { return; }
          buffer += decoder.decode(chunk.value, { stream: true });
          var index;
          while ((index = buffer.indexOf('\n\n')) >= 0) {
            handleServerEvent(buffer.slice(0, index), aiMsg);
            buffer = buffer.slice(index + 2);
          }
          return pump();
        });
      }
      return pump();
    }).catch(function (err) {
      aiMsg.error = err.message || '出错了';
    }).then(function () {
      aiMsg.streaming = false;
      state.ai.busy = false;
      updateSendState();
      renderAI();
      var last = $('ai-messages').lastElementChild;
      if (last && last.scrollIntoView) {
        last.scrollIntoView({ block: 'start', behavior: 'smooth' });
      } else {
        scrollAI();
      }
    });
  }

  function updateSendState() {
    $('btn-send').disabled = state.ai.busy;
    $('btn-send').textContent = state.ai.busy ? '…' : '发送';
  }

  function handleServerEvent(rawEvent, aiMsg) {
    var event = 'message';
    var data = '';
    rawEvent.split('\n').forEach(function (line) {
      if (line.indexOf('event:') === 0) { event = line.slice(6).trim(); }
      else if (line.indexOf('data:') === 0) { data += line.slice(5).trim(); }
    });
    if (!data) { return; }
    var payload;
    try { payload = JSON.parse(data); } catch (e) { return; }

    if (event === 'meta') {
      aiMsg.context = payload.context;
    } else if (event === 'delta') {
      aiMsg.raw += payload.text;
      aiMsg.text = stripProtocol(aiMsg.raw);
      if (aiMsg.node) {
        aiMsg.node.textContent = aiMsg.text || '…';
        scrollAI();
      }
    } else if (event === 'done') {
      aiMsg.blocks = payload.blocks || [];
      aiMsg.usage = payload.usage;
      aiMsg.historyText = payload.raw || '';
      if (payload.usage) {
        state.ai.tokens += (payload.usage.prompt || 0) + (payload.usage.completion || 0);
      }
    } else if (event === 'error') {
      aiMsg.error = payload.message;
    }
  }

  function scrollAI() {
    var body = $('ai-body');
    body.scrollTop = body.scrollHeight;
  }

  /* ---------------- 语音 ---------------- */

  function setMicState(name) {
    ['btn-mic', 'btn-voice'].forEach(function (id) {
      var btn = $(id);
      if (!btn) { return; }
      btn.classList.toggle('recording', name === 'recording');
      btn.classList.toggle('busy', name === 'busy');
      btn.disabled = name === 'busy';
      btn.title = name === 'recording' ? '再点一下结束'
        : (name === 'busy' ? '正在识别…' : '点一下开始说话');
    });
  }

  function toggleMic() {
    if (state.recording) {
      if (state.mediaRecorder && state.mediaRecorder.state !== 'inactive') {
        state.mediaRecorder.stop();
      }
      return;
    }

    if (!navigator.mediaDevices || !window.MediaRecorder) {
      window.alert('这个浏览器不支持录音，建议用 Chrome 或 Edge 打开。');
      return;
    }

    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
      state.audioChunks = [];
      var options = {};
      if (window.MediaRecorder.isTypeSupported('audio/webm;codecs=opus')) {
        options.mimeType = 'audio/webm;codecs=opus';
      }
      var recorder = new MediaRecorder(stream, options);
      state.mediaRecorder = recorder;

      recorder.ondataavailable = function (ev) {
        if (ev.data && ev.data.size) { state.audioChunks.push(ev.data); }
      };

      recorder.onstop = function () {
        stream.getTracks().forEach(function (track) { track.stop(); });
        state.recording = false;

        var blob = new Blob(state.audioChunks, { type: 'audio/webm' });
        if (blob.size < 1200) {
          setMicState('idle');
          setMeta('录得太短了，再说一次？', 'err');
          return;
        }

        setMicState('busy');
        fetch('/api/stt', {
          method: 'POST',
          headers: { 'Content-Type': 'audio/webm' },
          body: blob
        }).then(function (res) {
          return res.json().then(function (data) {
            if (!res.ok) { throw new Error(data.error || '识别失败'); }
            return data;
          });
        }).then(function (data) {
          setMicState('idle');
          if (!data.text) {
            setMeta('没听清，再说一次？', 'err');
            return;
          }
          var box = $('ai-text');
          box.value = (box.value ? box.value + ' ' : '') + data.text;
          box.focus();
        }).catch(function (err) {
          setMicState('idle');
          window.alert(err.message);
        });
      };

      recorder.start();
      state.recording = true;
      setMicState('recording');
    }).catch(function (err) {
      window.alert('拿不到麦克风：' + err.message + '\n（第一次用需要在浏览器里点「允许」）');
    });
  }

  function renderAI() {
    var list = $('ai-messages');
    var empty = $('ai-empty');
    state.ai.node = null;

    if (!state.ai.messages.length) {
      empty.style.display = '';
      list.innerHTML = '';
      return;
    }
    empty.style.display = 'none';

    list.innerHTML = state.ai.messages.map(function (msg, index) {
      return messageHTML(msg, index);
    }).join('');

    var last = state.ai.messages[state.ai.messages.length - 1];
    if (last && last.streaming) {
      state.ai.node = list.querySelector('[data-stream="1"]');
    }
    updateAiFooter();
  }

  function updateAiFooter() {
    var footer = $('ai-usage');
    if (!footer) { return; }
    if (state.ai.tokens > 0) {
      footer.textContent = '本次会话已用约 ' + state.ai.tokens.toLocaleString() + ' token';
      footer.style.display = '';
    } else {
      footer.style.display = 'none';
    }
  }

  function messageHTML(msg, index) {
    if (msg.role === 'user') {
      return '<div class="msg msg-user"><div class="bubble">' + esc(msg.text).replace(/\n/g, '<br>') + '</div></div>';
    }
    if (msg.error) {
      return '<div class="msg msg-ai"><div class="ai-error">' + esc(msg.error) +
             '<div class="ai-error-hint">可以在设置里检查一下 API key。</div></div></div>';
    }
    if (msg.streaming || !msg.blocks) {
      return '<div class="msg msg-ai"><div class="ai-stream" data-stream="1">' +
             esc(msg.text || '正在想…') + '</div></div>';
    }

    var parts = ['<div class="msg msg-ai">'];
    if (msg.context) {
      parts.push('<div class="ai-context">已读：第 ' + esc(msg.context.lines) + ' 行' +
        (msg.context.truncated ? '（文件较长，只发了相关部分）' : '') + '</div>');
    }
    msg.blocks.forEach(function (block, blockIndex) {
      parts.push(blockHTML(block, index, blockIndex));
    });
    parts.push('</div>');
    return parts.join('');
  }

  function blockHTML(block, msgIndex, blockIndex) {
    if (block.type === 'text') {
      return '<div class="ai-text">' + inline(block.text) + '</div>';
    }
    if (block.type === 'code') {
      return '<div class="ai-code"><pre>' + esc(block.code) + '</pre></div>';
    }
    if (block.type === 'choice') {
      return '<div class="ai-choices">' + (block.options || []).map(function (option) {
        return '<button class="chip">' + esc(option) + '</button>';
      }).join('') + '</div>';
    }
    if (block.type === 'ref') {
      var badge = block.ok
        ? '第 ' + block.start + (block.end > block.start ? '–' + block.end : '') + ' 行'
        : '未能定位';
      return '<div class="ai-ref' + (block.ok ? '' : ' bad') + '"' +
        (block.ok ? ' data-start="' + block.start + '"' : '') + '>' +
        '<span class="ref-badge">' + badge + (block.ok && block.count > 1 ? ' · 共' + block.count + '处' : '') + '</span>' +
        '<pre>' + esc(block.code) + '</pre></div>';
    }
    if (block.type === 'patch') {
      if (!block.ok) {
        return '<div class="ai-patch bad" data-mi="' + msgIndex + '" data-bi="' + blockIndex + '">' +
          '<div class="patch-head">建议改动 <span class="patch-badge">' + esc(block.reason || '无法定位') + '</span></div>' +
          '</div>';
      }
      var rows = (block.display && block.display.length)
        ? block.display.map(function (item) {
            var cls = item.op === '+' ? 'add' : (item.op === '-' ? 'del' : 'ctx');
            var sign = item.op === '+' ? '+ ' : (item.op === '-' ? '- ' : '  ');
            return '<div class="patch-line ' + cls + '">' + sign + esc(item.text) + '</div>';
          }).join('')
        : (block.old_lines || []).map(function (line) {
            return '<div class="patch-line del">- ' + esc(line) + '</div>';
          }).join('') + (block.new_lines || []).map(function (line) {
            return '<div class="patch-line add">+ ' + esc(line) + '</div>';
          }).join('');
      return '<div class="ai-patch" data-mi="' + msgIndex + '" data-bi="' + blockIndex + '">' +
        '<div class="patch-head">建议改动 <span class="patch-badge">第 ' + block.start +
          (block.end > block.start ? '–' + block.end : '') + ' 行</span></div>' +
        '<div class="patch-body">' + rows + '</div>' +
        (block.why ? '<div class="patch-why">' + esc(block.why) + '</div>' : '') +
        '<div class="patch-actions">' +
          '<button class="btn btn-primary btn-sm" data-apply="1">应用</button>' +
          '<button class="btn btn-ghost btn-sm" data-dismiss="1">不用了</button>' +
        '</div>' +
      '</div>';
    }
    return '';
  }

  function applyPatch(patchEl) {
    var msgIndex = parseInt(patchEl.dataset.mi, 10);
    var blockIndex = parseInt(patchEl.dataset.bi, 10);
    var msg = state.ai.messages[msgIndex];
    var block = msg && msg.blocks && msg.blocks[blockIndex];
    if (!block || !block.ok) { return; }

    var model = state.editor.getModel();
    var startLine = block.start;
    var endLine = block.end;
    var endColumn = model.getLineMaxColumn(endLine);
    var text = (block.new_lines || []).join('\n');

    model.pushEditOperations([], [{
      range: new state.monaco.Range(startLine, 1, endLine, endColumn),
      text: text
    }], function () { return null; });

    var apply = patchEl.querySelector('[data-apply]');
    if (apply) {
      apply.disabled = true;
      apply.textContent = '已应用';
    }
    patchEl.classList.add('applied');
    saveCurrent();
    gotoLine(startLine, 0);
  }

  function askAboutError() {
    var err = state.lastError;
    if (!err) { return; }
    var question = '我运行时出错了' + (err.line ? '（第 ' + err.line + ' 行）' : '') +
      '：' + (err.title || '') + '。为什么会这样？我该怎么改？';
    askAI(question);
  }

  function bindAI() {
    $('btn-send').onclick = function () {
      askAI($('ai-text').value);
    };
    $('btn-settings').onclick = openSettings;

    $('ai-text').addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' && !ev.shiftKey) {
        ev.preventDefault();
        askAI($('ai-text').value);
      }
    });

    $('btn-ai').onclick = function () {
      if (!state.ai.hasKey) { openSettings(); return; }
      askAI('看看我这段代码，有什么问题或者可以改进的地方？');
    };

    if ($('btn-mic')) { $('btn-mic').onclick = toggleMic; }
    if ($('btn-voice')) { $('btn-voice').onclick = toggleMic; }

    $('ai-messages').addEventListener('click', function (ev) {
      var ref = ev.target.closest('.ai-ref');
      if (ref && ref.dataset.start) { gotoLine(parseInt(ref.dataset.start, 10), 0); return; }

      var chip = ev.target.closest('.chip');
      if (chip) { askAI(chip.textContent); return; }

      var patch = ev.target.closest('.ai-patch');
      if (!patch) { return; }
      if (ev.target.closest('[data-apply]')) { applyPatch(patch); return; }
      if (ev.target.closest('[data-dismiss]')) {
        patch.classList.add('dismissed');
        return;
      }
      var line = patch.querySelector('.patch-badge');
      if (line && /第 \d/.test(line.textContent)) {
        var match = line.textContent.match(/第 (\d+)/);
        if (match) { gotoLine(parseInt(match[1], 10), 0); }
      }
    });
  }

  /* ---------------- 事件绑定 ---------------- */

  /* ---------------- 可拖动的分栏 ---------------- */

  var LAYOUT_DEFAULTS = { sidebar: 250, ai: 358, output: 272 };
  var LAYOUT_LIMITS = {
    sidebar: [176, 460],
    ai: [260, 820],
    output: [120, 680]
  };

  function loadLayout() {
    try {
      return JSON.parse(localStorage.getItem('pycoach.layout') || '{}') || {};
    } catch (e) {
      return {};
    }
  }

  function clampLayout(raw) {
    var out = {};
    ['sidebar', 'ai', 'output'].forEach(function (key) {
      var limits = LAYOUT_LIMITS[key];
      var value = Number(raw[key]);
      if (!value || isNaN(value)) { value = LAYOUT_DEFAULTS[key]; }
      out[key] = Math.round(Math.min(limits[1], Math.max(limits[0], value)));
    });

    // 中间编辑器至少要留 360px
    var maxSide = Math.max(LAYOUT_LIMITS.sidebar[0], window.innerWidth - 360 - out.ai);
    if (out.sidebar > maxSide) { out.sidebar = maxSide; }
    var maxAi = Math.max(LAYOUT_LIMITS.ai[0], window.innerWidth - 360 - out.sidebar);
    if (out.ai > maxAi) { out.ai = maxAi; }

    var maxOutput = Math.max(LAYOUT_LIMITS.output[0], window.innerHeight - 260);
    if (out.output > maxOutput) { out.output = maxOutput; }
    return out;
  }

  function applyLayout(raw) {
    var layout = clampLayout(raw);
    document.documentElement.style.setProperty('--sidebar-w', layout.sidebar + 'px');
    document.documentElement.style.setProperty('--ai-w', layout.ai + 'px');
    document.documentElement.style.setProperty('--output-h', layout.output + 'px');
    state.layout = layout;
  }

  function saveLayout() {
    try {
      localStorage.setItem('pycoach.layout', JSON.stringify(state.layout));
    } catch (e) { /* 隐私模式就算了 */ }
  }

  function initResizers() {
    applyLayout(loadLayout());

    function bind(id, key, sign) {
      var handle = $(id);
      if (!handle) { return; }

      handle.addEventListener('pointerdown', function (ev) {
        ev.preventDefault();
        try { handle.setPointerCapture(ev.pointerId); } catch (e) { /* 老浏览器 */ }
        handle.classList.add('active');
        document.body.classList.add('resizing');

        var startSize = state.layout[key];
        var startPos = key === 'output' ? ev.clientY : ev.clientX;

        function onMove(moveEv) {
          var delta = (key === 'output' ? moveEv.clientY : moveEv.clientX) - startPos;
          var next = Object.assign({}, state.layout);
          next[key] = startSize + delta * sign;
          applyLayout(next);
        }
        function onUp() {
          handle.classList.remove('active');
          document.body.classList.remove('resizing');
          handle.removeEventListener('pointermove', onMove);
          handle.removeEventListener('pointerup', onUp);
          handle.removeEventListener('pointercancel', onUp);
          saveLayout();
        }

        handle.addEventListener('pointermove', onMove);
        handle.addEventListener('pointerup', onUp);
        handle.addEventListener('pointercancel', onUp);
      });

      handle.addEventListener('dblclick', function () {
        var next = Object.assign({}, state.layout);
        next[key] = LAYOUT_DEFAULTS[key];
        applyLayout(next);
        saveLayout();
      });
    }

    bind('rz-sidebar', 'sidebar', 1);
    bind('rz-ai', 'ai', -1);
    bind('rz-output', 'output', -1);

    var resizeTimer = null;
    window.addEventListener('resize', function () {
      if (resizeTimer) { clearTimeout(resizeTimer); }
      resizeTimer = setTimeout(function () {
        applyLayout(state.layout || LAYOUT_DEFAULTS);
      }, 120);
    });
  }

  /* ---------------- 版本检查 ---------------- */

  var BUILD_STAMP = null;

  function checkBuild() {
    fetch('/api/health', { cache: 'no-store' })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        if (!data || !data.build) { return; }
        if (BUILD_STAMP === null) {
          BUILD_STAMP = data.build;
          return;
        }
        if (data.build !== BUILD_STAMP) {
          BUILD_STAMP = data.build;
          window.location.reload();
        }
      })
      .catch(function () {});
  }

  function bindUI() {
    initResizers();
    $('btn-run').onclick = run;
    $('btn-stop').onclick = stopRun;
    $('btn-new').onclick = newFile;
    $('btn-clear').onclick = clearOutput;
    $('btn-glossary').onclick = openGlossary;

    $('stdin').addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter') {
        ev.preventDefault();
        sendStdin();
      }
    });

    document.querySelectorAll('.mode-btn').forEach(function (btn) {
      btn.onclick = function () {
        var mode = btn.dataset.mode;
        if (mode === state.mode) { return; }
        state.mode = mode;
        document.querySelectorAll('.mode-btn').forEach(function (b) {
          b.classList.toggle('active', b === btn);
        });
        if (mode === 'free') {
          $('lesson-bar').hidden = true;
        } else if (mode === 'project') {
          if (state.currentSegment) {
            showProjectBar(state.currentSegment);
          } else {
            $('lesson-bar').hidden = true;
          }
        } else if (state.lastOpenStep) {
          showLessonBar(state.lastOpenStep);
        } else {
          $('lesson-bar').hidden = true;
        }
        renderSidebar();
      };
    });

    document.querySelectorAll('.tab').forEach(function (tab) {
      tab.onclick = function () { switchTab(tab.dataset.tab); };
    });

    document.addEventListener('keydown', function (ev) {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter') {
        ev.preventDefault();
        run();
      }
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 's') {
        ev.preventDefault();
        saveCurrent();
      }
    });

    window.addEventListener('beforeunload', function () {
      if (state.dirty) { saveCurrent(); }
    });

    bindAI();

    // 我这边一改代码，你切回窗口时页面会自动刷新成新版
    checkBuild();
    setInterval(checkBuild, 20000);
    window.addEventListener('focus', checkBuild);
  }

  /* ---------------- 启动 ---------------- */

  function boot() {
    Promise.all([api('/api/course'), api('/api/projects'), refreshFiles(), loadSettings()]).then(function (results) {
      state.course = results[0].projects || [];
      state.projects = results[1].projects || [];
      renderSidebar();

      var last = localStorage.getItem('pycoach.last');
      var exists = state.files.some(function (f) { return f.path === last; });
      if (last && exists) { return openFile(last); }

      var first = state.course[0] && state.course[0].steps[0];
      if (first) { return openStep(first); }
      setMeta('课程加载失败', 'err');
    }).catch(function (err) {
      setMeta('启动失败：' + err.message, 'err');
    });
  }

  window.__pycoachBoot = function (monaco) {
    state.monaco = monaco;
    defineTheme(monaco);
    createEditor(monaco);
    bindUI();
    boot();
  };
})();
