/* AI 学习台 · front-end (vanilla JS, no build step) */
(function () {
  'use strict';

  var TASKS = ['read', 'practice', 'review'];
  var TASK_LABELS = { read: '精读', practice: '动手', review: '复盘' };
  var TASK_TIMES = { read: '约 50 分钟', practice: '约 50 分钟', review: '约 20 分钟' };
  var VIEW_TITLES = {
    today: '今日学习',
    roadmap: '学习路线',
    knowledge: '知识与笔记',
    vault: '知识容器',
    stats: '学习统计',
    guide: '使用说明'
  };
  var SRC_BADGES = { repo: '原文', kb: '知识库', plan: '每日计划', root: '文档' };
  var DAILY_PATHS = [
    ['read', '精读', 'book'],
    ['practice', '动手', 'pen'],
    ['review', '复盘', 'spark']
  ];
  var CURATED_REPO_LINKS = [
    ['学习路线（六阶段）', 'Vibe Coding 零基础教程/02 AI 编程学习路线.md'],
    ['快速上手：10 分钟做出第一个网页', 'Vibe Coding 零基础教程/01 快速上手 Vibe Coding.md'],
    ['五大核心心法', 'Vibe Coding 零基础教程/30 经验技巧/01 Vibe Coding 五大核心心法.md'],
    ['对话工程技巧', 'Vibe Coding 零基础教程/30 经验技巧/02 Vibe Coding 对话工程技巧.md'],
    ['上下文管理技巧', 'Vibe Coding 零基础教程/30 经验技巧/03 Vibe Coding 上下文管理技巧.md'],
    ['幻觉和死循环处理', 'Vibe Coding 零基础教程/30 经验技巧/04 Vibe Coding 幻觉和死循环处理.md'],
    ['AI 编程概念大全', 'Vibe Coding 零基础教程/70 AI 编程概念大全/00 Vibe Coding 概念大全.md'],
    ['项目开发流程', 'Vibe Coding 零基础教程/20 项目实战/01 Vibe Coding 项目开发流程.md'],
    ['部署上线教程', 'Vibe Coding 零基础教程/20 项目实战/06 项目部署上线教程.md'],
    ['常见问题和解决', 'Vibe Coding 零基础教程/90 Vibe Coding 常见问题和解决.md'],
    ['Vibe Coding 资源大全', 'Vibe Coding 零基础教程/60 Vibe Coding 资源大全.md'],
    ['模型动态（评测与横评）', 'Vibe Coding 零基础教程/15 模型动态/00 模型动态导读.md']
  ];
  var SEARCH_TAGS = ['上下文', '提示词', 'RAG', 'MCP', 'Agent', '部署', '幻觉', 'MVP'];

  var ui = {
    view: 'today',
    modalDay: null,
    justCompletedDay: null,
    searchQuery: '',
    searchResults: null,
    searchLoading: false,
    focusSearch: false,
    knCategory: '全部',
    knQuery: '',
    knConceptId: null,
    knFocusSearch: false,
    knShowAi: false,
    knBusy: false,
    knView: 'cards',
    knMindRoot: null,
    knPendingImage: null,
    knAddName: '',
    knAddNote: '',
    knAuto: true,
    knDepth: 1
  };

  var state = {
    data: null,
    readonly: false
  };

  var saveTimers = {};
  var toastTimer = null;

  // ------------------------------------------------------------------ utils
  function $(sel, root) {
    return (root || document).querySelector(sel);
  }

  function $$(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function icon(name, extraClass) {
    return (
      '<svg class="icon ' +
      (extraClass || '') +
      '" aria-hidden="true"><use href="#i-' +
      name +
      '"></use></svg>'
    );
  }

  function pad2(n) {
    return String(n).padStart(2, '0');
  }

  function clamp(n, min, max) {
    return Math.max(min, Math.min(max, n));
  }

  function toast(message) {
    var el = $('#toast');
    if (!el) return;
    el.textContent = message;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.remove('show');
    }, 3000);
  }

  function parseHash() {
    var m = String(location.hash || '').match(/^#\/([a-z]+)/);
    var v = m ? m[1] : 'today';
    return VIEW_TITLES[v] ? v : 'today';
  }

  // ------------------------------------------------------------------ data helpers
  function currentDay() {
    return state.data ? state.data.stats.current_day : 1;
  }

  function allComplete() {
    return !!(state.data && state.data.stats.all_complete);
  }

  function dayByNo(n) {
    return state.data.days.filter(function (d) {
      return d.day === Number(n);
    })[0];
  }

  function emptyDayState() {
    return {
      tasks: { read: false, practice: false, review: false },
      quiz: { choice: null, correct: null },
      note: '',
      feynman: '',
      minutes: null,
      completed_at: null,
      updated_at: null
    };
  }

  function dayState(n) {
    if (!state.data) return emptyDayState();
    return state.data.progress.days[String(n)] || emptyDayState();
  }

  function ensureLocalDay(n) {
    var key = String(n);
    if (!state.data.progress.days[key]) {
      state.data.progress.days[key] = emptyDayState();
    }
    var ds = state.data.progress.days[key];
    if (!ds.tasks) ds.tasks = { read: false, practice: false, review: false };
    if (!ds.quiz) ds.quiz = { choice: null, correct: null };
    return ds;
  }

  function dayComplete(n) {
    var ds = dayState(n);
    return TASKS.every(function (t) {
      return !!(ds.tasks && ds.tasks[t]);
    });
  }

  function weekByNo(n) {
    return state.data.weeks.filter(function (w) {
      return w.week === Number(n);
    })[0];
  }

  function displayedDayNo() {
    return ui.justCompletedDay || currentDay();
  }

  function currentWeekNo() {
    return Math.floor((currentDay() - 1) / 7) + 1;
  }

  function viewHref(src, path) {
    return '/view?src=' + encodeURIComponent(src) + '&path=' + encodeURIComponent(path);
  }

  function readName(path) {
    var clean = path.indexOf('@kb/') === 0 ? path.slice(4) : path;
    var base = clean.split('/').pop();
    return base.replace(/\.md$/i, '');
  }

  function highlight(text, query) {
    var safe = esc(text || '');
    if (!query) return safe;
    try {
      var q = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      return safe.replace(new RegExp(q, 'gi'), function (m) {
        return '<mark>' + m + '</mark>';
      });
    } catch (e) {
      return safe;
    }
  }

  // ------------------------------------------------------------------ network
  async function loadData() {
    if (location.protocol === 'file:') {
      if (window.__STUDY_DATA__) {
        state.data = window.__STUDY_DATA__;
        state.readonly = true;
        return;
      }
      throw new Error('无法读取数据');
    }
    try {
      var res = await fetch('/api/state', { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      state.data = await res.json();
      state.readonly = false;
    } catch (err) {
      if (window.__STUDY_DATA__) {
        state.data = window.__STUDY_DATA__;
        state.readonly = true;
        return;
      }
      throw err;
    }
  }

  async function act(payload, options) {
    options = options || {};
    if (state.readonly) {
      toast('当前是只读快照，请双击「启动学习看板.bat」打开完整版');
      return null;
    }
    try {
      var res = await fetch('/api/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var json = await res.json();
      if (!json.ok) throw new Error(json.error || '操作失败');

      var prevCurrent = state.data.stats.current_day;
      var prevJust = ui.justCompletedDay;
      state.data = json.state;

      if (!options.silent) {
        if (payload.action === 'complete_day' || payload.action === 'toggle_task') {
          var target = Number(payload.day || prevCurrent);
          var ds = dayState(target);
          if (ds.completed_at && prevCurrent === target && state.data.stats.current_day > target) {
            ui.justCompletedDay = target;
          } else if (ui.justCompletedDay && !dayComplete(ui.justCompletedDay)) {
            ui.justCompletedDay = null;
          }
        } else if (payload.action === 'reset_progress') {
          ui.justCompletedDay = null;
          ui.modalDay = null;
        }
        if (prevJust && payload.action === 'reset_day') {
          ui.justCompletedDay = null;
        }
        render();
      }
      return json.state;
    } catch (err) {
      toast(err.message || '操作失败，请稍后重试');
      return null;
    }
  }

  async function knAct(payload) {
    if (state.readonly) {
      toast('当前是只读快照，请双击「启动学习看板.bat」打开完整版');
      return null;
    }
    try {
      var res = await fetch('/api/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var json = await res.json();
      if (!json.ok) throw new Error(json.error || '操作失败');
      state.data = json.state;
      var result = json.result || {};
      if (payload.action === 'kn_remove') {
        ui.knConceptId = null;
      } else if (result.id) {
        ui.knConceptId = result.id;
      }
      render();
      if (result.message) toast(result.message);
      return json;
    } catch (err) {
      toast(err.message || '知识容器操作失败，请稍后重试');
      return null;
    }
  }

  // ------------------------------------------------------------------ autosave
  function setSaveStatus(field, text, saved) {
    var el = document.getElementById('status-' + field);
    if (!el) return;
    el.textContent = text;
    el.classList.toggle('is-saved', !!saved);
  }

  function onAutosaveInput(ta) {
    var day = Number(ta.dataset.day);
    var field = ta.dataset.autosave;
    var ds = ensureLocalDay(day);
    ds[field] = ta.value;
    var counter = document.querySelector('[data-counter-for="' + field + '"]');
    if (counter) counter.textContent = ta.value.length + ' 字';
    setSaveStatus(field, '保存中…', false);
    var key = day + ':' + field;
    clearTimeout(saveTimers[key]);
    saveTimers[key] = setTimeout(function () {
      saveField(day, field);
    }, 650);
  }

  async function saveField(day, field) {
    var ta = document.querySelector('textarea[data-autosave="' + field + '"][data-day="' + day + '"]');
    var text = ta ? ta.value : dayState(day)[field] || '';
    var payload = {
      action: field === 'note' ? 'set_note' : 'set_feynman',
      day: day,
      text: text
    };
    var saved = await act(payload, { silent: true });
    if (!saved) {
      setSaveStatus(field, '保存失败，请重试', false);
      return;
    }
    var cur = dayState(day)[field] || '';
    if (ta && ta.value !== cur) {
      ensureLocalDay(day)[field] = ta.value;
      setSaveStatus(field, '保存中…', false);
      var key = day + ':' + field;
      clearTimeout(saveTimers[key]);
      saveTimers[key] = setTimeout(function () {
        saveField(day, field);
      }, 500);
    } else {
      setSaveStatus(field, '已保存', true);
    }
  }

  function statusInitial(field, ds) {
    var has = !!(ds[field] || '').trim();
    return (
      '<span class="save-status' +
      (has ? ' is-saved' : '') +
      '" id="status-' +
      field +
      '">' +
      (has ? '已保存' : '自动保存') +
      '</span>'
    );
  }

  // ------------------------------------------------------------------ view: today
  function taskCheck(dayNo, task, done) {
    return (
      '<button type="button" class="task-check' +
      (done ? ' is-done' : '') +
      '" data-toggle-task data-day="' +
      dayNo +
      '" data-task="' +
      task +
      '" aria-pressed="' +
      (done ? 'true' : 'false') +
      '" aria-label="' +
      (done ? '取消完成' : '标记完成') +
      TASK_LABELS[task] +
      '"' +
      (state.readonly ? ' disabled' : '') +
      '>' +
      icon('check') +
      '</button>'
    );
  }

  function readListHtml(day) {
    return (
      '<ul class="read-list">' +
      day.read
        .map(function (item) {
          var isKb = item.path.indexOf('@kb/') === 0;
          var clean = isKb ? item.path.slice(4) : item.path;
          var href = viewHref(isKb ? 'kb' : 'repo', clean);
          return (
            '<li class="read-item">' +
            '<a class="read-link" href="' +
            href +
            '" target="_blank" rel="noopener">' +
            '<span class="read-name">' +
            esc(readName(item.path)) +
            '</span>' +
            icon('arrow-up-right') +
            '</a>' +
            '<span class="read-tag">' +
            (isKb ? '知识库笔记' : '原文精读') +
            '</span>' +
            (item.focus ? '<p class="read-focus">' + esc(item.focus) + '</p>' : '') +
            '</li>'
          );
        })
        .join('') +
      '</ul>'
    );
  }

  function renderQuiz(day, ds) {
    var q = day.quiz;
    var answered = ds.quiz && ds.quiz.choice !== null && ds.quiz.choice !== undefined;
    var choice = answered ? ds.quiz.choice : null;
    var html = [];
    html.push('<section class="card quiz-card" aria-label="今日自测">');
    html.push(
      '<div class="section-head"><div><div class="kicker">今日自测</div><h2>检查一下，别急着翻答案</h2></div>' +
        '<span class="chip">' +
        (answered ? (ds.quiz.correct ? '已答对' : '已作答') : '未作答') +
        '</span></div>'
    );
    html.push('<p class="quiz-q">' + esc(q.q) + '</p>');
    html.push('<div class="quiz-options" role="group" aria-label="选项">');
    q.options.forEach(function (opt, i) {
      var cls = '';
      if (answered) {
        if (i === q.answer) cls = ' is-correct';
        else if (i === choice) cls = ' is-wrong';
        else cls = ' is-dim';
      }
      var mark = '';
      if (answered && i === q.answer) mark = icon('check', 'icon-xs');
      else if (answered && i === choice && !ds.quiz.correct) mark = icon('x', 'icon-xs');
      html.push(
        '<button type="button" class="quiz-option' +
          cls +
          '" data-quiz-choice data-day="' +
          day.day +
          '" data-choice="' +
          i +
          '"' +
          (answered || state.readonly ? ' disabled' : '') +
          '><span class="opt-letter">' +
          'ABCD'[i] +
          '</span><span class="opt-text">' +
          esc(opt) +
          '</span>' +
          mark +
          '</button>'
      );
    });
    html.push('</div>');
    if (answered) {
      html.push(
        '<div class="quiz-result ' +
          (ds.quiz.correct ? 'ok' : 'bad') +
          '" role="status"><div class="quiz-result-title">' +
          (ds.quiz.correct ? '回答正确' : '回答错误，正确答案是 ' + 'ABCD'[q.answer]) +
          '</div><p>' +
          esc(q.explain) +
          '</p><button type="button" class="btn btn-ghost btn-sm" data-reset-quiz data-day="' +
          day.day +
          '">重新作答</button></div>'
      );
    }
    html.push('</section>');
    return html.join('');
  }

  function renderFeynman(day, ds) {
    return (
      '<section class="card feynman-card" aria-label="费曼题">' +
      '<div class="section-head"><div><div class="kicker">费曼题</div><h2>讲给一个外行听</h2></div>' +
      statusInitial('feynman', ds) +
      '</div>' +
      '<p class="feynman-q">' +
      esc(day.feynman) +
      '</p>' +
      '<textarea class="textarea" data-autosave="feynman" data-day="' +
      day.day +
      '" rows="4" placeholder="先合上笔记，用自己的话写 3-5 句。卡住的地方，就是还没懂的地方。"' +
      (state.readonly ? ' readonly' : '') +
      '>' +
      esc(ds.feynman || '') +
      '</textarea>' +
      '<div class="textarea-foot"><span class="hint">写完读一遍；能讲清楚，才算真的学会。</span>' +
      '<span class="counter" data-counter-for="feynman">' +
      (ds.feynman || '').length +
      ' 字</span></div></section>'
    );
  }

  function renderNote(day, ds) {
    return (
      '<section class="card note-card" aria-label="学习笔记">' +
      '<div class="section-head"><div><div class="kicker">学习笔记</div><h2>记下今天的理解与疑问</h2></div>' +
      statusInitial('note', ds) +
      '</div>' +
      '<textarea class="textarea" data-autosave="note" data-day="' +
      day.day +
      '" rows="5" placeholder="记下：新学到的、还没想通的、明天要做的第一件事……"' +
      (state.readonly ? ' readonly' : '') +
      '>' +
      esc(ds.note || '') +
      '</textarea>' +
      '<div class="textarea-foot"><span class="hint">笔记保存在本地，可在「学习统计」中回看，也可以一键导出 Markdown。</span>' +
      '<span class="counter" data-counter-for="note">' +
      (ds.note || '').length +
      ' 字</span></div></section>'
    );
  }

  function renderWeekRail(day) {
    var week = weekByNo(day.week);
    var wDone = week.days.filter(function (d) {
      return dayComplete(d.day);
    }).length;
    var mini = week.days
      .map(function (d) {
        var done = dayComplete(d.day);
        var cur = d.day === currentDay() && !allComplete();
        return (
          '<button type="button" class="mini-day' +
          (done ? ' done' : '') +
          (cur ? ' current' : '') +
          '" data-open-day="' +
          d.day +
          '" title="第 ' +
          d.day +
          ' 天 · ' +
          esc(d.title) +
          '" aria-label="第 ' +
          d.day +
          ' 天 ' +
          esc(d.title) +
          '">' +
          (done ? icon('check', 'icon-xs') : pad2(d.day)) +
          '</button>'
        );
      })
      .join('');
    return (
      '<section class="card rail-card week-rail">' +
      '<div class="kicker">本周 · 第 ' +
      week.week +
      ' 周</div>' +
      '<h3>' +
      esc(week.title) +
      '</h3>' +
      '<p class="rail-sub">' +
      esc(week.theme) +
      '</p>' +
      '<div class="mini-days">' +
      mini +
      '</div>' +
      '<div class="week-rail-meta"><span>本周完成 <strong>' +
      wDone +
      ' / 7</strong></span><span>共 84 天</span></div>' +
      '<p class="rail-sub" style="margin-top:10px">' +
      esc(week.summary) +
      '</p>' +
      '</section>'
    );
  }

  function renderReviewRail(day) {
    var prevs = [day.day - 1, day.day - 3, day.day - 7].filter(function (p) {
      return p >= 1 && dayComplete(p);
    });
    var body;
    if (!prevs.length) {
      body =
        '<div class="empty-state" style="padding:18px">完成头几天后，这里会出现间隔复习题。</div>';
    } else {
      body =
        '<div class="review-list">' +
        prevs
          .map(function (p) {
            var pd = dayByNo(p);
            return (
              '<div class="review-item"><div class="review-item-top"><span class="review-day">第 ' +
              p +
              ' 天</span><span class="review-title">' +
              esc(pd.title) +
              '</span></div><p class="review-q">' +
              esc(pd.feynman) +
              '</p><button type="button" class="review-open" data-open-day="' +
              p +
              '">打开并回顾 ' +
              icon('arrow-right', 'icon-xs') +
              '</button></div>'
            );
          })
          .join('') +
        '</div>';
    }
    return (
      '<section class="card rail-card review-rail">' +
      '<div class="kicker">温故</div>' +
      '<h3>间隔复习</h3>' +
      body +
      '</section>'
    );
  }

  function renderQuickLinks() {
    var profile = state.data.profile;
    var mapHref = viewHref('kb', '00-学习地图.md');
    return (
      '<section class="card rail-card quick-rail">' +
      '<div class="kicker">快捷入口</div>' +
      '<h3>继续探索</h3>' +
      '<div class="quick-list">' +
      '<a class="quick-link" href="' +
      mapHref +
      '" target="_blank" rel="noopener">' +
      icon('map') +
      '<span>学习地图（84 天总览）</span>' +
      icon('arrow-up-right') +
      '</a>' +
      '<a class="quick-link" href="' +
      viewHref('root', '今日计划.md') +
      '" target="_blank" rel="noopener">' +
      icon('file') +
      '<span>今日计划 Markdown</span>' +
      icon('arrow-up-right') +
      '</a>' +
      '<a class="quick-link" href="/api/export" download="study-notes.md">' +
      icon('download') +
      '<span>导出我的学习笔记</span>' +
      icon('arrow-right') +
      '</a>' +
      '<a class="quick-link" href="' +
      esc(profile.video_course || '#') +
      '" target="_blank" rel="noopener">' +
      icon('play') +
      '<span>配套视频课（B 站）</span>' +
      icon('external') +
      '</a>' +
      '</div>' +
      '</section>'
    );
  }

  function renderTodayActions(day, ds, completed) {
    var all = allComplete();
    var btn = '';
    if (completed) {
      btn = all
        ? '<button type="button" class="btn btn-primary" data-continue>查看学习统计 ' + icon('arrow-right') + '</button>'
        : '<button type="button" class="btn btn-primary" data-continue>开始第 ' +
          (day.day + 1) +
          ' 天 ' +
          icon('arrow-right') +
          '</button>';
    } else {
      btn =
        '<button type="button" class="btn btn-primary" data-complete-day data-day="' +
        day.day +
        '"' +
        (state.readonly ? ' disabled' : '') +
        '>' +
        icon('check') +
        ' 完成今日学习</button>';
    }
    return (
      '<div class="card day-actions">' +
      '<div class="minutes-box"><label for="minutes-input">今天实际学了</label>' +
      '<input id="minutes-input" type="number" min="0" max="720" step="5" inputmode="numeric" value="' +
      (ds.minutes || '') +
      '" placeholder="' +
      state.data.meta.daily_minutes +
      '"' +
      (state.readonly ? ' disabled' : '') +
      '><span>分钟</span></div>' +
      '<div class="actions-right">' +
      '<a class="btn btn-ghost" href="' +
      viewHref('root', '今日计划.md') +
      '" target="_blank" rel="noopener">' +
      icon('file') +
      ' 今日计划 Markdown</a>' +
      btn +
      '</div></div>'
    );
  }

  function renderToday() {
    var dayNo = displayedDayNo();
    var day = dayByNo(dayNo);
    var ds = dayState(dayNo);
    var week = weekByNo(day.week);
    var completed = dayComplete(dayNo);
    var all = allComplete();
    var doneCount = TASKS.filter(function (t) {
      return ds.tasks && ds.tasks[t];
    }).length;
    var showDoneBanner = all || (ui.justCompletedDay && completed);

    var html = [];
    html.push('<div class="today-wrap">');

    if (showDoneBanner) {
      var title = all && !ui.justCompletedDay ? '84 天全部完成，恭喜毕业！' : '第 ' + dayNo + ' 天完成！';
      var desc = all
        ? '你已经走完这套计划。接下来保持每周一个小项目、两篇输出，让学习继续滚动。'
        : '已记录 ' +
          (ds.completed_at || state.data.today) +
          ' 的打卡，连续打卡 ' +
          state.data.stats.streak +
          ' 天。休息一下，或者趁热继续下一天。';
      html.push(
        '<div class="done-banner"><div class="done-icon">' +
          icon('check') +
          '</div><div><strong>' +
          title +
          '</strong><p>' +
          desc +
          '</p></div><button type="button" class="btn btn-primary" data-continue>' +
          (all ? '查看学习统计' : '开始第 ' + (dayNo + 1) + ' 天') +
          ' ' +
          icon('arrow-right') +
          '</button></div>'
      );
    }

    html.push(
      '<section class="hero" aria-label="今日计划">' +
        '<div class="hero-copy">' +
        '<div class="hero-kicker"><span class="chip">第 ' +
        week.week +
        ' 周</span><span>' +
        esc(day.phase) +
        '</span></div>' +
        '<h1 class="hero-title"><span class="hero-day">第 ' +
        day.day +
        ' 天</span> · ' +
        esc(day.title) +
        '</h1>' +
        '<p class="hero-focus">' +
        esc(day.focus) +
        '</p>' +
        '<div class="hero-meta"><span>' +
        icon('clock', 'icon-xs') +
        ' 预计 ' +
        state.data.meta.daily_minutes +
        ' 分钟</span><span>' +
        icon('target', 'icon-xs') +
        ' 主题：' +
        esc(day.week_theme) +
        '</span><span>' +
        icon('circle-check', 'icon-xs') +
        ' 三件事 ' +
        doneCount +
        ' / 3</span></div>' +
        '</div>' +
        '<div class="hero-side"><div class="hero-stamp"><span class="hero-stamp-num">' +
        pad2(day.day) +
        '</span><span class="hero-stamp-sub">DAY / 84</span></div>' +
        (completed ? '<span class="hero-complete-note">' + icon('check', 'icon-xs') + ' 今日已完成</span>' : '') +
        '</div>' +
        '</section>'
    );

    // task card
    html.push(
      '<div class="today-cols"><div class="today-main">' +
        '<section class="card tasks-card" aria-label="今日三件事">' +
        '<div class="section-head"><div><div class="kicker">今日三件事</div><h2>读完 · 做出 · 讲明白</h2></div>' +
        '<div class="task-progress"><span>' +
        doneCount +
        ' / 3</span><div class="progress-track sm"><span style="width:' +
        Math.round((doneCount / 3) * 100) +
        '%"></span></div></div></div>' +
        '<div class="task-list">'
    );

    // read task
    html.push(
      '<div class="task' +
        (ds.tasks.read ? ' is-done' : '') +
        '">' +
        taskCheck(day.day, 'read', !!ds.tasks.read) +
        '<div class="task-body"><div class="task-head"><span class="task-icon">' +
        icon('book') +
        '</span><h3>精读</h3><span class="task-time">' +
        TASK_TIMES.read +
        '</span></div>' +
        readListHtml(day) +
        '</div></div>'
    );

    // practice task
    html.push(
      '<div class="task' +
        (ds.tasks.practice ? ' is-done' : '') +
        '">' +
        taskCheck(day.day, 'practice', !!ds.tasks.practice) +
        '<div class="task-body"><div class="task-head"><span class="task-icon">' +
        icon('pen') +
        '</span><h3>动手</h3><span class="task-time">' +
        TASK_TIMES.practice +
        '</span></div><p class="practice-text">' +
        esc(day.practice) +
        '</p><span class="deliverable">' +
        icon('file') +
        '<span>交付物：' +
        esc(day.output) +
        '</span></span></div></div>'
    );

    // review task
    html.push(
      '<div class="task' +
        (ds.tasks.review ? ' is-done' : '') +
        '">' +
        taskCheck(day.day, 'review', !!ds.tasks.review) +
        '<div class="task-body"><div class="task-head"><span class="task-icon">' +
        icon('spark') +
        '</span><h3>复盘</h3><span class="task-time">' +
        TASK_TIMES.review +
        '</span></div><p class="review-prompt">' +
        esc(day.review_prompt) +
        '</p><p class="feynman-inline"><strong>费曼题</strong> ' +
        esc(day.feynman) +
        '</p></div></div>'
    );

    html.push('</div></section>');
    html.push(renderQuiz(day, ds));
    html.push(renderFeynman(day, ds));
    html.push(renderNote(day, ds));
    html.push(renderTodayActions(day, ds, completed));
    html.push('</div><aside class="today-rail">');
    html.push(renderWeekRail(day));
    html.push(renderReviewRail(day));
    html.push(renderQuickLinks());
    html.push('</aside></div></div>');
    return html.join('');
  }

  // ------------------------------------------------------------------ view: roadmap
  function renderRoadmap() {
    var current = currentDay();
    var all = allComplete();
    var phaseData = state.data.stats.phases || [];
    var html = [];
    html.push(
      '<div class="page-head"><h1>学习路线</h1><p>84 天分成 12 周、三个阶段：先做出东西，再补原理与工程，最后完成一个拿得出手的作品。点击任意一天查看详细任务，也可以处理历史记录。</p></div>'
    );
    state.data.meta.phases.forEach(function (phase, pi) {
      var stat = phaseData[pi] || { done: 0, total: 28 };
      var weeks = state.data.weeks.filter(function (w) {
        return w.phase === phase.name;
      });
      html.push(
        '<section class="phase-block"><div class="phase-head"><div><div class="kicker">' +
          esc(phase.range || '') +
          '</div><h2 class="phase-title">' +
          esc(phase.name) +
          '</h2><p class="phase-goal">' +
          esc(phase.goal || '') +
          '</p></div><div class="phase-count"><strong>' +
          stat.done +
          '</strong> / ' +
          stat.total +
          ' 天</div></div><div class="weeks-stack">'
      );
      weeks.forEach(function (w) {
        var wDone = w.days.filter(function (d) {
          return dayComplete(d.day);
        }).length;
        html.push(
          '<article class="card week-card"><div class="week-head"><div><span class="chip">第 ' +
            w.week +
            ' 周</span><h3>' +
            esc(w.title) +
            '</h3><p class="week-theme">' +
            esc(w.theme) +
            '</p></div><div class="week-meta"><span class="week-ratio">' +
            wDone +
            ' / 7</span><div class="progress-track sm"><span style="width:' +
            Math.round((wDone / 7) * 100) +
            '%"></span></div></div></div><div class="week-days">'
        );
        w.days.forEach(function (d) {
          var done = dayComplete(d.day);
          var cur = d.day === current && !all && !done;
          html.push(
            '<button type="button" class="day-cell' +
              (done ? ' done' : '') +
              (cur ? ' current' : '') +
              '" data-open-day="' +
              d.day +
              '" aria-label="第 ' +
              d.day +
              ' 天 ' +
              esc(d.title) +
              (done ? '，已完成' : cur ? '，今天' : '') +
              '"><span class="dc-top"><span>第 ' +
              d.day +
              ' 天</span><span class="dc-state">' +
              (done ? icon('check') : '') +
              '</span></span><span class="dc-title">' +
              esc(d.title) +
              '</span>' +
              (cur ? '<span class="dc-flag">今天</span>' : '') +
              '</button>'
          );
        });
        html.push('</div></article>');
      });
      html.push('</div></section>');
    });
    return html.join('');
  }

  // ------------------------------------------------------------------ view: knowledge
  function renderSearchResults() {
    if (ui.searchResults === null && !ui.searchLoading) return '';
    if (ui.searchLoading) {
      return '<div class="search-results"><div class="search-results-head"><span>正在搜索…</span></div></div>';
    }
    var results = ui.searchResults || [];
    var q = ui.searchQuery;
    var html = [];
    html.push('<div class="search-results"><div class="search-results-head"><span>关于「' + esc(q) + '」的 ' + results.length + ' 条结果</span><button type="button" class="btn btn-ghost btn-sm" data-search-clear>清除</button></div>');
    if (!results.length) {
      html.push('<div class="empty-state">没有找到相关内容。换个更短的关键词试试，比如「上下文」「部署」「RAG」。</div>');
    } else {
      results.forEach(function (r) {
        html.push(
          '<a class="result" href="' +
            viewHref(r.src, r.path) +
            '" target="_blank" rel="noopener"><div class="result-head"><span class="result-title">' +
            highlight(r.title, q) +
            '</span><span class="result-badge src-' +
            r.src +
            '">' +
            (SRC_BADGES[r.src] || '文档') +
            '</span></div><div class="result-path">' +
            esc(r.path) +
            '</div>' +
            (r.snippet ? '<p class="result-snippet">' + highlight(r.snippet, q) + '</p>' : '') +
            '</a>'
        );
      });
    }
    html.push('</div>');
    return html.join('');
  }

  function renderKnowledge() {
    var kb = state.data.kb || [];
    var html = [];
    html.push(
      '<div class="page-head"><h1>知识与笔记</h1><p>把「原文精读」和「个人提炼」放在一起：左边是系统整理的章节笔记，右边是鱼皮原教程。搜索框会同时检索 84 天计划、知识库和原文。想把概念连成网络，去 <a href="#/vault">知识容器</a>。</p></div>'
    );
    html.push(
      '<form class="card search-card" id="search-form" role="search"><svg class="icon" aria-hidden="true"><use href="#i-search"></use></svg><input id="search-input" type="search" autocomplete="off" placeholder="搜索：上下文、RAG、部署、幻觉……" value="' +
        esc(ui.searchQuery) +
        '" aria-label="搜索知识库"><button type="submit" class="btn btn-primary">搜索</button></form>'
    );
    html.push(
      '<div class="search-hint"><span>试试：</span>' +
        SEARCH_TAGS.map(function (t) {
          return '<button type="button" class="search-tag" data-search-tag="' + esc(t) + '">' + esc(t) + '</button>';
        }).join('') +
        '</div>'
    );
    html.push(renderSearchResults());

    html.push(
      '<div class="kb-section"><div class="section-head"><h2>个人知识库</h2><span class="section-note">' +
        kb.length +
        ' 篇提炼笔记 · 点击在线阅读</span></div>'
    );
    if (!kb.length) {
      html.push('<div class="empty-state">知识库章节还没有生成。运行 <code>python tools/study.py build</code> 后再刷新。</div>');
    } else {
      html.push('<div class="kb-grid">');
      kb.forEach(function (item, i) {
        html.push(
          '<a class="kb-card" href="' +
            viewHref('kb', item.file) +
            '" target="_blank" rel="noopener"><span class="kb-num">' +
            esc(item.num || pad2(i + 1)) +
            '</span><span class="kb-title">' +
            esc(item.title) +
            '</span><p class="kb-summary">' +
            esc(item.summary || '打开阅读本章笔记。') +
            '</p><span class="kb-more">阅读笔记 ' +
            icon('arrow-right', 'icon-xs') +
            '</span></a>'
        );
      });
      html.push('</div>');
    }
    html.push('</div>');

    html.push(
      '<div class="kb-section"><div class="section-head"><h2>原文精读入口</h2><span class="section-note">来自程序员鱼皮《Vibe Coding 零基础入门教程》</span></div><div class="card kb-links">'
    );
    CURATED_REPO_LINKS.forEach(function (row) {
      html.push(
        '<a class="kb-link" href="' +
          viewHref('repo', row[1]) +
          '" target="_blank" rel="noopener">' +
          icon('file') +
          '<span>' +
          esc(row[0]) +
          '</span><span class="kb-link-tag">原文</span></a>'
      );
    });
    html.push('</div></div>');
    html.push(
      '<p class="credits">完整原文仓库：<a href="' +
        esc(state.data.meta.source_repo) +
        '" target="_blank" rel="noopener">github.com/liyupi/ai-guide</a>（CC BY-NC-SA 4.0，仅限个人学习）。知识库笔记是个人学习提炼，不能替代原文中的配图和案例。</p>'
    );
    return html.join('');
  }

  async function doSearch(query) {
    ui.searchQuery = query;
    ui.searchResults = null;
    ui.searchLoading = true;
    ui.focusSearch = false;
    render();
    if (!query) {
      ui.searchLoading = false;
      ui.searchResults = [];
      render();
      return;
    }
    try {
      var res = await fetch('/api/search?q=' + encodeURIComponent(query), { cache: 'no-store' });
      var json = await res.json();
      ui.searchResults = json.results || [];
    } catch (err) {
      ui.searchResults = [];
      toast('搜索失败：' + (err.message || '请稍后重试'));
    }
    ui.searchLoading = false;
    ui.focusSearch = true;
    render();
  }

  // ------------------------------------------------------------------ view: stats
  function renderStats() {
    var st = state.data.stats;
    var hours = (st.minutes_total / 60).toFixed(1);
    var html = [];
    html.push(
      '<div class="page-head"><h1>学习统计</h1><p>看得见的进步，才更容易坚持。这里记录你完成的天数、连续打卡、自测正确率，以及留下的笔记与费曼回答。</p></div>'
    );
    html.push('<div class="kpi-grid">');
    html.push(
      '<div class="kpi"><div class="kpi-label">' +
        icon('circle-check') +
        '已完成</div><div class="kpi-value">' +
        st.completed_days +
        '<small>/ 84 天</small></div><div class="kpi-note">任务完成 ' +
        st.tasks_done +
        ' / ' +
        st.tasks_total +
        '</div></div>'
    );
    html.push(
      '<div class="kpi"><div class="kpi-label">' +
        icon('bolt') +
        '连续打卡</div><div class="kpi-value">' +
        st.streak +
        '<small>天</small></div><div class="kpi-note">累计学习 ' +
        st.active_days +
        ' 天</div></div>'
    );
    html.push(
      '<div class="kpi"><div class="kpi-label">' +
        icon('target') +
        '自测正确率</div><div class="kpi-value">' +
        (st.quiz_answered ? st.quiz_accuracy + '<small>%</small>' : '—') +
        '</div><div class="kpi-note">' +
        (st.quiz_answered ? '答对 ' + st.quiz_correct + ' / ' + st.quiz_answered + ' 题' : '还没有作答记录') +
        '</div></div>'
    );
    html.push(
      '<div class="kpi"><div class="kpi-label">' +
        icon('clock') +
        '累计投入</div><div class="kpi-value">' +
        hours +
        '<small>小时</small></div><div class="kpi-note">按实际记录，未记录按 2 小时/天估算</div></div>'
    );
    html.push('</div>');

    // charts row
    html.push('<div class="stats-grid">');
    html.push('<section class="card chart-card"><h3>12 周进度</h3><div class="week-chart">');
    st.weekly.forEach(function (w) {
      var pct = Math.round((w.done / w.total) * 100);
      var isCur = w.week === currentWeekNo() && !allComplete();
      html.push(
        '<div class="bar-col' +
          (isCur ? ' is-current' : '') +
          '" title="第 ' +
          w.week +
          ' 周 · ' +
          w.done +
          '/7"><span class="bar-value">' +
          w.done +
          '</span><div class="bar-track"><span class="bar-fill" style="height:' +
          pct +
          '%"></span></div><span class="bar-label">W' +
          w.week +
          '</span></div>'
      );
    });
    html.push('</div></section>');

    html.push('<section class="card stats-card"><h3>阶段进度</h3>');
    st.phases.forEach(function (p) {
      var pct = Math.round((p.done / p.total) * 100);
      html.push(
        '<div class="phase-row"><div class="phase-row-top"><span class="phase-row-name">' +
          esc(p.name) +
          '</span><span>' +
          p.done +
          ' / ' +
          p.total +
          '</span></div><div class="progress-track"><span style="width:' +
          pct +
          '%"></span></div><div class="phase-row-sub">' +
          esc(p.goal || '') +
          '</div></div>'
      );
    });
    html.push('</section></div>');

    // journal
    var journal = [];
    state.data.days.forEach(function (d) {
      var ds = dayState(d.day);
      if (ds.note || ds.feynman || (ds.quiz && ds.quiz.choice !== null && ds.quiz.choice !== undefined)) {
        journal.push({ day: d, ds: ds });
      }
    });
    journal.sort(function (a, b) {
      return b.day.day - a.day.day;
    });
    html.push(
      '<section class="card stats-card"><div class="section-head"><div><h3 style="margin:0">我的笔记与回答</h3></div><div class="guide-actions" style="margin-top:0"><a class="btn btn-ghost btn-sm" href="/api/export" download="study-notes.md">' +
        icon('download') +
        ' 导出全部笔记</a></div></div>'
    );
    if (!journal.length) {
      html.push('<div class="empty-state">还没有笔记或回答。在「今日学习」里写下费曼回答和笔记，它们会出现在这里。</div>');
    } else {
      html.push('<div class="journal-list">');
      journal.slice(0, 24).forEach(function (item) {
        var d = item.day;
        var ds = item.ds;
        var text = ds.note || ds.feynman || '';
        if (!text && ds.quiz && ds.quiz.choice !== null) {
          text = '自测：选择 ' + 'ABCD'[ds.quiz.choice] + '，' + (ds.quiz.correct ? '回答正确。' : '回答错误。');
        }
        var date = (ds.completed_at || ds.updated_at || '').slice(0, 10);
        html.push(
          '<button type="button" class="journal-item" data-open-day="' +
            d.day +
            '"><div class="journal-item-top"><span class="journal-day">第 ' +
            d.day +
            ' 天</span><span class="journal-title">' +
            esc(d.title) +
            '</span>' +
            (date ? '<span class="journal-date">' + esc(date) + '</span>' : '') +
            '</div><p class="journal-text">' +
            esc(text) +
            '</p></button>'
        );
      });
      html.push('</div>');
    }
    html.push('</section>');
    return html.join('');
  }

  // ------------------------------------------------------------------ view: guide
  function renderGuide() {
    var p = state.data.profile;
    var meta = state.data.meta;
    var html = [];
    html.push(
      '<div class="page-head"><h1>使用说明</h1><p>这不是一份“看完就忘”的资料合集，而是一套每天可以照着走的学习系统：路线、任务、材料、自测、复盘和记录都在同一处。</p></div>'
    );
    html.push('<div class="profile-row"><span class="chip">' +
      esc(p.background) +
      '</span><span class="chip">' +
      esc(p.daily_minutes) +
      ' 分钟 / 天</span><span class="chip">目标：' +
      esc(p.goal) +
      '</span><span class="chip">' +
      meta.total_weeks +
      ' 周 · ' +
      meta.total_days +
      ' 天</span></div>');

    html.push('<div class="guide-grid">');
    html.push(
      '<section class="card guide-card"><h3>每天怎么用（约 2 小时）</h3><ol class="guide-steps"><li><strong>打开看板</strong>：双击工作区里的「启动学习看板.bat」，浏览器会打开今日学习页。</li><li><strong>精读（约 50 分钟）</strong>：点击今日阅读材料，在原文阅读页里读完，重点看任务里标注的章节。</li><li><strong>动手（约 50 分钟）</strong>：按「动手」卡片完成练习，交付物尽量落地成一个链接、文件或一段记录。</li><li><strong>复盘（约 20 分钟）</strong>：做自测、写费曼回答和笔记，勾选三件事，点「完成今日学习」。</li><li><strong>放进容器</strong>：把今天新学的概念放进「知识容器」，自动展开关联概念，写一句自己的理解。</li><li><strong>每周日</strong>：看「学习统计」，回看笔记，完成当周复盘。</li></ol><p class="muted">按顺序推进即可，不必被日历追着跑；漏掉一天不会丢进度。如果某天状态好，也可以连续推进两天。</p></section>'
    );
    html.push(
      '<section class="card guide-card"><h3>让 AI 当你的学习教练</h3><p>本系统内置了一份学习教练说明。每天可以对 DSH 说：</p><div class="codeblock">请阅读 I:\\CC\\study\\学习教练SOP.md，然后开始今天的辅导：\n先问我 3 个问题了解状态，再讲今日重点，\n最后检查我的自测和费曼回答。</div><div class="guide-actions"><a class="btn btn-primary" href="' +
        viewHref('root', '学习教练SOP.md') +
        '" target="_blank" rel="noopener">' +
        icon('compass') +
        ' 打开学习教练 SOP</a><a class="btn btn-ghost" href="' +
        viewHref('kb', '00-学习地图.md') +
        '" target="_blank" rel="noopener">' +
        icon('map') +
        ' 打开学习地图</a></div><p class="muted" style="margin-top:12px">教练会先读你的进度和今日计划，再用提问、讲解、检查的方式陪你学，而不是把整篇教程复制给你。</p></section>'
    );
    html.push(
      '<section class="card guide-card"><h3>知识容器怎么用</h3><ol class="guide-steps"><li><strong>放入</strong>：输入概念名或粘贴链接；也可以「添加图片」、直接粘贴或拖入图片。勾选「自动展开关联概念」，放入后自动分类并保存。</li><li><strong>自动分类</strong>：按关键词归到 AI 基础 / 编程基础 / 工程与上线 / 产品与增长 / 学习方法；自动分类不准时，在卡片详情里手动改。</li><li><strong>继续衍生</strong>：在卡片详情里点「继续衍生 / 深度展开」，或切到「思维导图」视图，点击任意节点以它为中心看关系。</li><li><strong>写下理解</strong>：填写「我的理解」、标记掌握度，自测题先想再展开答案。</li><li><strong>自动归档</strong>：每个概念同步为 <code>知识容器/分类/&lt;分类&gt;/&lt;概念&gt;.md</code>（改了分类会自动移动）；移除的卡片归档到 <code>知识容器/归档/</code>，不会丢。</li></ol><p class="muted">可选 AI：在「AI 设置」填一个 OpenAI 兼容接口，就能自动补充卡片、提炼链接正文、识别图片（AI 识图需要模型支持视觉）；不配置也能用内置图谱、自动分类、链接和图片。</p></section>'
    );
    html.push(
      '<section class="card guide-card"><h3>命令行速查</h3><p>看板能做的事，命令行也能做，适合喜欢终端或想批量操作的时候。</p><div class="codeblock">python tools/study.py today        # 查看今日计划\npython tools/study.py done         # 完成今日三件事\npython tools/study.py done read    # 只标记精读完成\npython tools/study.py quiz B       # 回答今日自测\npython tools/study.py note "..."   # 追加今日笔记\npython tools/study.py feynman "..."# 保存费曼回答\npython tools/study.py status       # 查看进度\npython tools/study.py review       # 间隔复习清单\npython tools/study.py search RAG   # 搜索知识库\npython tools/study.py serve        # 启动看板\npython tools/study.py build        # 重建计划与导出\npython tools/study.py reset --yes  # 清空进度\n\npython tools/study.py kb list      # 知识容器：查看概念\npython tools/study.py kb add "技术栈" --note "我的理解"\npython tools/study.py kb show "技术栈"\npython tools/study.py kb expand "技术栈" --depth 2\npython tools/study.py kb ai "技术栈"   # 需先配置 AI\npython tools/study.py kb export    # 导出 知识容器/我的知识容器.md\npython tools/study.py kb config --base-url https://api.deepseek.com/v1 --model deepseek-chat --api-key sk-...</div></section>'
    );
    html.push(
      '<section class="card guide-card"><h3>工作区地图</h3><ul class="guide-list"><li><strong>README.md</strong>：总入口与使用说明。</li><li><strong>学习教练SOP.md</strong>：让 AI 以教练方式陪学的完整指令。</li><li><strong>knowledge-base/</strong>：13 篇个人知识库笔记（含学习地图、术语表、排错手册、学习法）。</li><li><strong>每日计划/</strong>：84 天的 Markdown 版本，可直接用 Obsidian / Typora 阅读。</li><li><strong>今日计划.md</strong>：当前一天的 Markdown 版本。</li><li><strong>学习记录/我的学习笔记.md</strong>：自动导出的学习记录。</li><li><strong>plan/</strong>：12 周计划数据，改 JSON 即可调整课程安排。</li><li><strong>tools/study.py</strong>：计划生成、看板服务、打卡与导出脚本。</li><li><strong>tools/knowledge.py + knowledge_seeds.py</strong>：知识容器引擎与内置概念图谱。</li><li><strong>知识容器/</strong>：我的知识容器.md（总览）、分类/（每个概念一张卡片，按分类归档，可放进 Obsidian）、媒体/（图片知识点）、归档/（移除的概念存档）、README.md（说明）。</li><li><strong>data/progress.json</strong>：学习进度与笔记（私有，不要公开上传）。</li><li><strong>data/knowledge.json + ai_config.json</strong>：知识容器数据与可选 AI 配置（含 Key，私有）。</li><li><strong>CHANGELOG.md</strong>：版本更新记录；各目录的 README.md 说明该目录的内容与维护方式。</li><li><strong>dashboard/</strong>：本地看板页面。</li><li><strong>ai-guide-main/</strong>：程序员鱼皮原教程（只读参考，约 410 篇中文 Markdown，另含英文/繁体翻译）。</li><li><strong>archive/</strong>：原始快照压缩包与来源清单；<strong>CHANGELOG.md</strong> 记录版本更新。</li></ul></section>'
    );
    html.push(
      '<section class="card guide-card"><h3>内容来源与许可</h3><p class="credits">原始内容：<a href="' +
        esc(p.source_repo) +
        '" target="_blank" rel="noopener">github.com/liyupi/ai-guide</a>《Vibe Coding 零基础入门教程》，作者 <strong>程序员鱼皮</strong>。文档与配图采用 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a> 协议：可分享、可改编，需署名、<strong>禁止商业使用</strong>、衍生作品需同协议。本学习系统只做个人学习用途的导航、提炼与练习设计。</p><p class="credits">配套视频课：<a href="' +
        esc(p.video_course) +
        '" target="_blank" rel="noopener">B 站 · ss475098271</a> ｜ <a href="' +
        esc(p.video_course_alt) +
        '" target="_blank" rel="noopener">鱼皮 AI 导航课程页</a>。视频课为独立付费课程，是否购买完全自愿；本系统不依赖它也能完整学习。</p></section>'
    );
    html.push('</div>');

    html.push(
      '<div class="danger-zone"><div><strong>重置学习进度</strong><p>清空 84 天的打卡、自测、费曼回答与笔记，回到第 1 天。知识库、知识容器与计划内容不会受影响，但操作不可撤销。</p></div><button type="button" class="btn btn-danger" data-reset-progress' +
        (state.readonly ? ' disabled' : '') +
        '>' +
        icon('refresh') +
        ' 重置进度</button></div>'
    );
    return html.join('');
  }

  // ------------------------------------------------------------------ view: knowledge vault
  function knData() {
    return (state.data && state.data.knowledge) || {
      concepts: [],
      relations: [],
      categories: [],
      rel_labels: {},
      rel_labels_in: {},
      mastery_labels: ['新学', '理解了', '会用了', '能讲清楚'],
      ai: {},
      stats: {},
      updated_at: ''
    };
  }

  function knById(id) {
    return (knData().concepts || []).filter(function (c) {
      return c.id === id;
    })[0];
  }

  function knRelations(cid) {
    var kn = knData();
    var byId = {};
    (kn.concepts || []).forEach(function (c) {
      byId[c.id] = c;
    });
    var out = [];
    (kn.relations || []).forEach(function (r) {
      if (r.from === cid && byId[r.to]) {
        out.push({ label: (kn.rel_labels || {})[r.type] || r.type, other: byId[r.to] });
      } else if (r.to === cid && byId[r.from]) {
        out.push({
          label: (kn.rel_labels_in || {})[r.type] || (kn.rel_labels || {})[r.type] || r.type,
          other: byId[r.from]
        });
      }
    });
    return out;
  }

  function knDots(level) {
    var html = '<span class="kn-dots" aria-hidden="true">';
    for (var i = 0; i < 4; i++) {
      html += '<span class="kn-dot' + (i < level ? ' on' : '') + '"></span>';
    }
    return html + '</span>';
  }

  function knMasteryLabel(level) {
    var labels = knData().mastery_labels || [];
    return labels[level] || labels[0] || '新学';
  }

  // ------------------------------ mind map
  function knMindRelLabel(kn, edge) {
    var labels = edge.dir === 'out' ? kn.rel_labels || {} : kn.rel_labels_in || {};
    return labels[edge.type] || (kn.rel_labels || {})[edge.type] || edge.type;
  }

  function knBuildMind(rootId, kn) {
    var byId = {};
    (kn.concepts || []).forEach(function (c) {
      byId[c.id] = c;
    });
    var adj = {};
    (kn.relations || []).forEach(function (r) {
      if (!byId[r.from] || !byId[r.to]) return;
      (adj[r.from] = adj[r.from] || []).push({ to: r.to, type: r.type, dir: 'out' });
      (adj[r.to] = adj[r.to] || []).push({ to: r.from, type: r.type, dir: 'in' });
    });
    var rank = { 'out:part': 0, 'in:part': 1, 'out:related': 2, 'in:related': 3, 'out:prereq': 4, 'in:prereq': 5, 'out:apply': 6, 'in:apply': 7 };
    function edgeRank(e) {
      var r = rank[e.dir + ':' + e.type];
      return r === undefined ? 9 : r;
    }
    var visited = {};
    visited[rootId] = true;
    var count = 1;
    var truncated = false;
    var CAP = 48;
    var root = { id: rootId, label: byId[rootId].name, cat: byId[rootId].category, relLabel: '', type: '', children: [] };
    var level1 = (adj[rootId] || []).slice().sort(function (a, b) {
      return edgeRank(a) - edgeRank(b);
    });
    level1.forEach(function (e) {
      if (visited[e.to]) return;
      if (count >= CAP) {
        truncated = true;
        return;
      }
      visited[e.to] = true;
      count++;
      var node = { id: e.to, label: byId[e.to].name, cat: byId[e.to].category, relLabel: knMindRelLabel(kn, e), type: e.type, children: [] };
      var sub = (adj[e.to] || []).filter(function (x) {
        return x.type === 'part' && !visited[x.to];
      });
      sub.sort(function (a, b) {
        return edgeRank(a) - edgeRank(b);
      });
      sub.forEach(function (x) {
        if (visited[x.to]) return;
        if (count >= CAP) {
          truncated = true;
          return;
        }
        visited[x.to] = true;
        count++;
        node.children.push({ id: x.to, label: byId[x.to].name, cat: byId[x.to].category, relLabel: knMindRelLabel(kn, x), type: x.type, children: [] });
      });
      root.children.push(node);
    });
    return { root: root, truncated: truncated };
  }

  function knTextWidth(text, size) {
    var w = 0;
    var s = String(text || '');
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (ch.charCodeAt(0) > 255) w += size * 1.02;
      else if (/[A-Z0-9]/.test(ch)) w += size * 0.68;
      else w += size * 0.56;
    }
    return w;
  }

  function knFitText(text, maxWidth, size) {
    text = String(text || '');
    if (knTextWidth(text, size) <= maxWidth) return text;
    var out = '';
    for (var i = 0; i < text.length; i++) {
      if (knTextWidth(out + text[i] + '…', size) > maxWidth) break;
      out += text[i];
    }
    return out + '…';
  }

  function knLayoutMind(tree) {
    var rowH = 38;
    var padX = 18;
    var padY = 22;
    var gapX = 54;
    var font = 12;
    var levelW = [];
    (function collect(n, depth) {
      n.depth = depth;
      n.w = Math.max(78, Math.min(168, 44 + knTextWidth(knFitText(n.label, 130, font), font)));
      levelW[depth] = Math.max(levelW[depth] || 0, n.w);
      n.children.forEach(function (ch) {
        collect(ch, depth + 1);
      });
    })(tree.root, 0);
    var xPos = [];
    var acc = padX;
    for (var d = 0; d < levelW.length; d++) {
      xPos[d] = acc;
      acc += levelW[d] + gapX;
    }
    var width = acc - gapX + padX + 10;
    var leaf = 0;
    (function place(n) {
      n.x = xPos[n.depth];
      if (!n.children.length) {
        n.y = padY + leaf * rowH;
        leaf++;
      } else {
        n.children.forEach(place);
        n.y = (n.children[0].y + n.children[n.children.length - 1].y) / 2;
      }
    })(tree.root);
    var height = Math.max(padY * 2 + rowH, padY * 2 + leaf * rowH);
    var parts = [];
    function drawEdges(n) {
      n.children.forEach(function (ch) {
        var x1 = n.x + n.w;
        var y1 = n.y + 15;
        var x2 = ch.x;
        var y2 = ch.y + 15;
        var dPath = 'M' + x1 + ' ' + y1 + ' C' + (x1 + 26) + ' ' + y1 + ' ' + (x2 - 26) + ' ' + y2 + ' ' + x2 + ' ' + y2;
        parts.push('<path class="kn-mind-edge type-' + esc(ch.type) + (ch.type === 'related' ? ' is-dashed' : '') + '" d="' + dPath + '" fill="none"></path>');
        parts.push('<text class="kn-mind-edge-label type-' + esc(ch.type) + '" x="' + (x2 - 10) + '" y="' + (y2 - 9) + '" text-anchor="end">' + esc(ch.relLabel) + '</text>');
        drawEdges(ch);
      });
    }
    drawEdges(tree.root);
    function drawNodes(n) {
      var isRoot = n === tree.root;
      var label = knFitText(n.label, Math.max(40, n.w - 36), font);
      parts.push('<g class="kn-mind-node' + (isRoot ? ' is-root' : '') + '" data-kn-mind-node="' + esc(n.id) + '" tabindex="0" role="button" aria-label="以 ' + esc(n.label) + ' 为中心展开">');
      parts.push('<title>' + esc(n.label + ' · ' + (n.cat || '未分类')) + '</title>');
      parts.push('<rect class="kn-mind-box" x="' + n.x + '" y="' + n.y + '" width="' + n.w + '" height="30" rx="15"></rect>');
      parts.push('<circle class="kn-mind-dot ' + knCatClass(n.cat) + '" cx="' + (n.x + 14) + '" cy="' + (n.y + 15) + '" r="4"></circle>');
      parts.push('<text class="kn-mind-text" x="' + (n.x + 23) + '" y="' + (n.y + 19) + '">' + esc(label) + '</text>');
      parts.push('</g>');
      n.children.forEach(drawNodes);
    }
    drawNodes(tree.root);
    return { width: width, height: height, svg: parts.join('') };
  }

  function knCatClass(cat) {
    var cats = knData().categories || [];
    var idx = cats.indexOf(cat || '未分类');
    return 'cat-' + (idx < 0 ? 5 : idx);
  }

  function renderKnMind(kn, filtered) {
    var concepts = kn.concepts || [];
    var pool = filtered && filtered.length ? filtered : concepts;
    var rootId = ui.knMindRoot;
    var inPool = pool.some(function (c) {
      return c.id === rootId;
    });
    if (!rootId || !knById(rootId) || !inPool) {
      var techRoot = pool.filter(function (c) {
        return c.id === 'tech-stack';
      })[0];
      if (techRoot) {
        rootId = techRoot.id;
      } else {
        var degree = {};
        (kn.relations || []).forEach(function (r) {
          degree[r.from] = (degree[r.from] || 0) + 1;
          degree[r.to] = (degree[r.to] || 0) + 1;
        });
        var best = pool.slice().sort(function (a, b) {
          return (degree[b.id] || 0) - (degree[a.id] || 0);
        })[0];
        rootId = (best || pool[0] || concepts[0] || {}).id;
      }
      ui.knMindRoot = rootId;
    }
    var tree = knBuildMind(rootId, kn);
    var laid = knLayoutMind(tree);
    var html = [];
    html.push('<section class="card kn-mind-card">');
    html.push(
      '<div class="kn-mind-head"><div><div class="kicker">MIND MAP</div><h2>思维导图</h2><p class="hint">以「' +
        esc(tree.root.label) +
        '」为中心：第一层是包含、相关、前置等直接关系，第二层继续展开「包含」的子概念。点击任意节点可切换中心。</p></div><div class="kn-mind-actions"><label class="kn-mind-pick">中心<select id="kn-mind-root" aria-label="思维导图中心">'
    );
    pool.forEach(function (c) {
      html.push('<option value="' + esc(c.id) + '"' + (c.id === rootId ? ' selected' : '') + '>' + esc(c.name) + '</option>');
    });
    html.push('</select></label><button type="button" class="btn btn-ghost btn-sm" data-kn-open-root="' + esc(rootId) + '">' + icon('pen') + ' 打开卡片</button></div></div>');
    html.push(
      '<div class="kn-mind-legend"><span><i class="kn-legend-line type-part"></i>包含</span><span><i class="kn-legend-line type-related"></i>相关</span><span><i class="kn-legend-line type-prereq"></i>前置</span><span><i class="kn-legend-line type-apply"></i>应用</span>' +
        (tree.truncated ? '<span class="kn-mind-warn">节点较多，仅显示前 48 个；点击节点切换中心可看其他分支</span>' : '') +
        '</div>'
    );
    html.push(
      '<div class="kn-mind-scroll"><svg class="kn-mind-svg" width="' +
        laid.width +
        '" height="' +
        laid.height +
        '" viewBox="0 0 ' +
        laid.width +
        ' ' +
        laid.height +
        '" role="img" aria-label="以' +
        esc(tree.root.label) +
        '为中心的思维导图">' +
        laid.svg +
        '</svg></div>'
    );
    if (!tree.root.children.length) {
      html.push('<div class="empty-state">「' + esc(tree.root.label) + '」还没有关联概念。回到列表卡片点开它，用「继续衍生」展开，或在「我的理解」里提到已学概念，系统会自动连线。</div>');
    }
    html.push('</section>');
    return html.join('');
  }

  function renderVault() {
    var kn = knData();
    var concepts = kn.concepts || [];
    var st = kn.stats || {};
    var counts = st.by_category || {};
    var ai = kn.ai || {};
    var q = (ui.knQuery || '').trim().toLowerCase();
    var activeCat = ui.knCategory || '全部';
    var cats = (kn.categories || []).filter(function (cat) {
      return (counts[cat] || 0) > 0 || cat === activeCat;
    });
    var filtered = concepts.filter(function (c) {
      if (activeCat !== '全部' && c.category !== activeCat) return false;
      if (!q) return true;
      var hay = [c.name, (c.aliases || []).join(' '), c.summary || '', c.note || '', c.category || '', (c.points || []).join(' ')]
        .join(' ')
        .toLowerCase();
      return hay.indexOf(q) !== -1;
    });

    var html = [];
    html.push(
      '<div class="page-head"><h1>知识容器</h1><p>把今天学到的概念放进来：自动分类、自动展开关联概念（知识衍生）、生成可复习的卡片，还能用思维导图看关系。每个概念都可以写下「我的理解」、标记掌握度；支持链接和图片知识点，并自动归档到 <code>知识容器/</code>（总览、分类、归档、媒体）。</p></div>'
    );

    html.push('<div class="kn-overview">');
    html.push(
      '<div class="kn-stat card"><span class="kn-stat-label">' +
        icon('layers') +
        '概念</span><strong class="kn-stat-value">' +
        (st.concepts || 0) +
        '</strong><span class="kn-stat-note">已放入容器</span></div>'
    );
    html.push(
      '<div class="kn-stat card"><span class="kn-stat-label">' +
        icon('bookmark') +
        '关联</span><strong class="kn-stat-value">' +
        (st.relations || 0) +
        '</strong><span class="kn-stat-note">概念之间的关系</span></div>'
    );
    html.push(
      '<div class="kn-stat card"><span class="kn-stat-label">' +
        icon('circle-check') +
        '已理解</span><strong class="kn-stat-value">' +
        (st.mastered || 0) +
        '</strong><span class="kn-stat-note">掌握度 ≥ 理解了</span></div>'
    );
    html.push(
      '<div class="kn-stat card"><span class="kn-stat-label">' +
        icon('spark') +
        '能讲清</span><strong class="kn-stat-value">' +
        (st.expert || 0) +
        '</strong><span class="kn-stat-note">掌握度 = 能讲清楚</span></div>'
    );
    html.push('</div>');

    html.push(
      '<section class="card kn-add-card"><form id="kn-add-form" class="kn-add-form"><div class="kn-add-row"><input id="kn-add-input" type="text" autocomplete="off" placeholder="输入一个概念（如：技术栈），或粘贴链接 https://..." value="' +
        esc(ui.knAddName || '') +
        '"><button class="btn btn-primary" type="submit"' +
        (state.readonly || ui.knBusy ? ' disabled' : '') +
        '>' +
        icon('spark') +
        ' ' +
        (ui.knPendingImage ? '放入图片并生成知识点' : '放入容器') +
        '</button></div>' +
        '<textarea id="kn-add-note" class="textarea kn-add-note" rows="2" placeholder="用你自己的话记一句（可选）：它是什么、解决什么问题、今天在哪见到它……">' +
        esc(ui.knAddNote || '') +
        '</textarea>' +
        '<div class="kn-add-media"><button type="button" class="btn btn-ghost btn-sm" data-kn-pick-image' +
        (state.readonly || ui.knBusy ? ' disabled' : '') +
        '>' +
        icon('file') +
        ' 添加图片</button><input type="file" id="kn-image-file" accept="image/*" hidden><span class="hint">复制链接直接粘贴；图片可粘贴或拖入，自动归类并保存到 知识容器/媒体</span></div>'
    );
    if (ui.knPendingImage) {
      html.push(
        '<div class="kn-pending-img"><img src="' +
          esc(ui.knPendingImage.dataUrl) +
          '" alt="待放入的图片"><div class="kn-pending-meta"><strong>待生成图片知识点</strong><span>' +
          esc(ui.knPendingImage.filename || '图片') +
          ' · ' +
          Math.max(1, Math.round((ui.knPendingImage.size || 0) / 1024)) +
          ' KB</span></div><button type="button" class="btn btn-ghost btn-sm" data-kn-clear-image>' +
          icon('x') +
          ' 移除</button></div>'
      );
    }
    html.push(
      '<div class="kn-add-opts"><label class="check-label"><input type="checkbox" id="kn-auto"' +
        (ui.knAuto !== false ? ' checked' : '') +
        '> 自动展开关联概念</label><select id="kn-depth" aria-label="展开层数"><option value="1"' +
        (Number(ui.knDepth) === 1 ? ' selected' : '') +
        '>展开 1 层</option><option value="2"' +
        (Number(ui.knDepth) === 2 ? ' selected' : '') +
        '>深度展开 2 层</option></select><span class="hint">放入后自动分类并保存；没有内置词条的概念会先留一张空白卡，等你写理解或配置 AI 深化。</span></div></form></section>'
    );

    html.push(
      '<div class="card kn-toolbar"><div class="kn-tabs"><button type="button" class="kn-tab' +
        (activeCat === '全部' ? ' active' : '') +
        '" data-kn-cat="全部">全部<small>' +
        concepts.length +
        '</small></button>'
    );
    cats.forEach(function (cat) {
      html.push(
        '<button type="button" class="kn-tab' +
          (activeCat === cat ? ' active' : '') +
          '" data-kn-cat="' +
          esc(cat) +
          '">' +
          esc(cat) +
          '<small>' +
          (counts[cat] || 0) +
          '</small></button>'
      );
    });
    html.push('</div><div class="kn-tools">');
    html.push(
      '<form id="kn-filter-form" class="kn-filter-form"><input id="kn-search" type="search" autocomplete="off" placeholder="筛选概念：名称 / 要点 / 笔记" value="' +
        esc(ui.knQuery) +
        '" aria-label="筛选概念"><button class="btn btn-ghost btn-sm" type="submit">筛选</button>' +
        (ui.knQuery ? '<button class="btn btn-ghost btn-sm" type="button" data-kn-search-clear>清除</button>' : '') +
        '</form>'
    );
    html.push(
      '<button type="button" class="btn btn-ghost btn-sm' +
        (ui.knView === 'mind' ? ' is-on' : '') +
        '" data-kn-view-toggle>' +
        icon('map') +
        (ui.knView === 'mind' ? ' 卡片视图' : ' 思维导图') +
        '</button>'
    );
    html.push(
      '<button type="button" class="btn btn-ghost btn-sm" data-kn-toggle-ai>' +
        icon('compass') +
        ' AI 设置</button><a class="btn btn-ghost btn-sm" href="/api/kn/export" download="knowledge-container.md">' +
        icon('download') +
        ' 导出</a><a class="btn btn-ghost btn-sm" href="' +
        viewHref('root', '知识容器/我的知识容器.md') +
        '" target="_blank" rel="noopener">' +
        icon('file') +
        ' 在线查看</a>'
    );
    html.push('</div></div>');

    html.push(
      '<section class="card kn-ai-card" id="kn-ai-panel"' +
        (ui.knShowAi ? '' : ' hidden') +
        '><div class="section-head"><div><div class="kicker">可选设置</div><h2>AI 深化设置</h2></div><span class="chip">' +
        (ai.configured ? '已配置' : '未配置') +
        '</span></div><p class="hint">配置一个 OpenAI 兼容接口后，「AI 深化」可以自动补充卡片、提炼链接正文、识别图片。API Key 只保存在本机 <code>data/ai_config.json</code>（不会上传）；不配置也可以使用内置概念图谱、链接和图片。</p><form id="kn-ai-form" class="kn-ai-form"><div class="kn-ai-grid"><label>接口地址<input name="base_url" type="text" autocomplete="off" value="' +
        esc(ai.base_url || 'https://api.deepseek.com/v1') +
        '"></label><label>模型<input name="model" type="text" autocomplete="off" value="' +
        esc(ai.model || 'deepseek-chat') +
        '"></label><label>API Key<input name="api_key" type="password" autocomplete="off" placeholder="' +
        (ai.configured ? '已配置（留空则不修改）' : 'sk-...') +
        '"></label></div><div class="guide-actions"><button class="btn btn-primary btn-sm" type="submit">保存 AI 配置</button><button class="btn btn-ghost btn-sm" type="button" data-kn-ai-clear>清除配置</button><span class="hint">当前：' +
        (ai.configured ? 'AI 扩展已启用' : '仅内置图谱模式') +
        '</span></div></form></section>'
    );

    html.push(
      '<div class="kn-list-head"><span>' +
        (q || activeCat !== '全部'
          ? '筛选结果：' + filtered.length + ' / ' + concepts.length + ' 个概念'
          : '共 ' + concepts.length + ' 个概念 · 按分类排列') +
        '</span><span>' +
        (kn.updated_at ? '更新于 ' + esc((kn.updated_at || '').replace('T', ' ')) : '') +
        '</span></div>'
    );

    if (!concepts.length) {
      html.push(
        '<div class="card kn-empty"><h2>容器还是空的</h2><p>从今天学到的第一个概念开始。输入一个词，或点下面的推荐：</p><div class="kn-suggest">' +
          ['技术栈', 'Git', 'RAG', 'MCP', 'Agent', '部署上线']
            .map(function (name) {
              return '<button type="button" class="search-tag" data-kn-suggest="' + esc(name) + '">' + esc(name) + '</button>';
            })
            .join('') +
          '</div><p class="hint">也可以粘贴一条链接（https://...），系统会抓取标题并提炼要点。</p></div>'
      );
    } else if (!filtered.length) {
      html.push(
        '<div class="card kn-empty"><h2>没有匹配的概念</h2><p>换个关键词，或点击上方分类查看全部概念。</p><div class="kn-suggest"><button type="button" class="search-tag" data-kn-search-clear>清除筛选</button></div></div>'
      );
    } else if (ui.knView === 'mind') {
      html.push(renderKnMind(kn, filtered));
    } else {
      html.push('<div class="kn-grid">');
      filtered.forEach(function (c) {
        var level = Math.max(0, Math.min(3, Number(c.mastery) || 0));
        html.push(
          '<button type="button" class="kn-card" data-kn-open="' +
            esc(c.id) +
            '" aria-label="打开概念 ' +
            esc(c.name) +
            '"><span class="kn-card-top"><span class="kn-cat">' +
            esc(c.category || '未分类') +
            '</span><span class="kn-mastery">' +
            knDots(level) +
            ' ' +
            esc(knMasteryLabel(level)) +
            '</span></span><span class="kn-card-title">' +
            esc(c.name) +
            '</span><span class="kn-card-summary">' +
            esc(c.summary || (c.note ? c.note : '还没有摘要，点击补充你的理解。')) +
            '</span><span class="kn-card-foot"><span>' +
            esc(c.source_label || '手动添加') +
            (c.ai_filled ? ' · AI 提炼' : '') +
            '</span><span class="kn-pending">' +
            (Number(c.pending) > 0 ? '可展开 ' + c.pending + ' 个' : '') +
            '</span></span></button>'
        );
      });
      html.push('</div>');
    }
    return html.join('');
  }

  function renderKnModal(root, focus) {
    var kn = knData();
    var c = knById(ui.knConceptId);
    if (!c) {
      ui.knConceptId = null;
      root.innerHTML = '';
      document.body.style.overflow = '';
      return;
    }
    var level = Math.max(0, Math.min(3, Number(c.mastery) || 0));
    var ai = kn.ai || {};
    var rels = knRelations(c.id);
    var aliases = (c.aliases || []).filter(function (a) {
      return a && a !== c.name;
    });
    var html = [];
    html.push('<div class="modal-backdrop" data-close-backdrop><div class="modal kn-modal" role="dialog" aria-modal="true" aria-labelledby="kn-modal-title">');
    html.push('<button type="button" class="icon-btn modal-close" aria-label="关闭">' + icon('x') + '</button>');
    html.push(
      '<div class="modal-kicker">' +
        esc(c.category || '未分类') +
        ' · ' +
        esc(c.source_label || '概念卡') +
        (c.ai_filled ? ' · AI 提炼' : '') +
        '</div>'
    );
    html.push('<h2 class="modal-title" id="kn-modal-title">' + esc(c.name) + '</h2>');
    if (aliases.length) html.push('<p class="modal-focus">又名：' + esc(aliases.join(' / ')) + '</p>');
    html.push('<div class="kn-mastery-row"><span class="kn-mastery-label">掌握度</span>');
    (kn.mastery_labels || []).forEach(function (label, i) {
      html.push(
        '<button type="button" class="kn-mastery-btn' +
          (i === level ? ' active' : '') +
          '" data-kn-mastery="' +
          i +
          '" data-kn-id="' +
          esc(c.id) +
          '"' +
          (state.readonly ? ' disabled' : '') +
          '>' +
          (i + 1) +
          ' · ' +
          esc(label) +
          '</button>'
      );
    });
    html.push('</div>');
    html.push('<div class="kn-cat-pick"><label for="kn-cat-change">分类</label><select id="kn-cat-change" data-kn-id="' + esc(c.id) + '"' + (state.readonly ? ' disabled' : '') + '>');
    (kn.categories || []).forEach(function (cat) {
      html.push('<option value="' + esc(cat) + '"' + ((c.category || '未分类') === cat ? ' selected' : '') + '>' + esc(cat) + '</option>');
    });
    html.push('</select><span class="hint">' + (c.category_auto ? '自动分类，不准可以手动改' : '已手动分类') + '；改分类会自动把归档文件移动到新文件夹</span></div>');

    if (c.summary) {
      html.push('<div class="modal-section"><h4>' + icon('book', 'icon-xs') + ' 一句话</h4><p class="modal-text">' + esc(c.summary) + '</p></div>');
    }

    html.push(
      '<div class="modal-section"><h4>' +
        icon('pen', 'icon-xs') +
        ' 我的理解</h4><textarea id="kn-note" class="textarea" rows="4" placeholder="用你自己的话写：它是什么、什么时候用、我踩过什么坑……">' +
        esc(c.note || '') +
        '</textarea><div class="guide-actions"><button type="button" class="btn btn-primary btn-sm" data-kn-save-note data-kn-id="' +
        esc(c.id) +
        '"' +
        (state.readonly ? ' disabled' : '') +
        '>' +
        icon('check') +
        ' 保存理解</button><span class="hint">你的理解会一直保留，不会被自动生成的内容覆盖。</span></div></div>'
    );

    if (c.points && c.points.length) {
      html.push('<div class="modal-section"><h4>' + icon('layers', 'icon-xs') + ' 关键要点</h4><ul class="kn-points">');
      c.points.forEach(function (p) {
        html.push('<li>' + esc(p) + '</li>');
      });
      html.push('</ul></div>');
    }

    if (c.analogy || c.example || c.pitfall) {
      html.push('<div class="modal-section"><h4>' + icon('spark', 'icon-xs') + ' 类比、例子与误区</h4>');
      if (c.analogy) html.push('<p class="kn-kv"><strong>生活类比：</strong>' + esc(c.analogy) + '</p>');
      if (c.example) html.push('<p class="kn-kv"><strong>例子：</strong>' + esc(c.example) + '</p>');
      if (c.pitfall) html.push('<p class="kn-kv"><strong>常见误区：</strong>' + esc(c.pitfall) + '</p>');
      html.push('</div>');
    }

    if (c.quiz && c.quiz.length) {
      html.push('<div class="modal-section"><h4>' + icon('target', 'icon-xs') + ' 自测（先想再展开）</h4>');
      c.quiz.forEach(function (q) {
        html.push(
          '<details class="kn-quiz"><summary>Q：' +
            esc(q.q || '') +
            '</summary><p>A：' +
            esc(q.a || '') +
            '</p></details>'
        );
      });
      html.push('</div>');
    }

    if (rels.length) {
      html.push('<div class="modal-section"><h4>' + icon('map', 'icon-xs') + ' 关联概念（点击跳转）</h4><div class="kn-rel-list">');
      rels.forEach(function (r) {
        html.push(
          '<button type="button" class="kn-rel" data-kn-open="' +
            esc(r.other.id) +
            '"><span class="kn-rel-label">' +
            esc(r.label) +
            '</span><span>' +
            esc(r.other.name) +
            '</span>' +
            icon('arrow-right', 'icon-xs') +
            '</button>'
        );
      });
      html.push('</div></div>');
    }

    if (c.kb || (c.links && c.links.length) || (c.images && c.images.length) || c.file) {
      html.push('<div class="modal-section"><h4>' + icon('file', 'icon-xs') + ' 来源与延伸</h4>');
      if (c.kb) {
        html.push(
          '<p class="kn-kv"><strong>配套章节：</strong><a href="' +
            viewHref('kb', c.kb) +
            '" target="_blank" rel="noopener">' +
            esc(c.kb) +
            '</a></p>'
        );
      }
      if (c.file) {
        html.push(
          '<p class="kn-kv"><strong>归档文件：</strong><a href="' +
            viewHref('vault', c.file) +
            '" target="_blank" rel="noopener">' +
            icon('file', 'icon-xs') +
            ' 知识容器/' +
            esc(c.file) +
            '</a></p>'
        );
      }
      (c.links || []).forEach(function (l) {
        html.push(
          '<p class="kn-kv"><a class="kn-link" href="' +
            esc(l.url) +
            '" target="_blank" rel="noopener">' +
            icon('external', 'icon-xs') +
            ' ' +
            esc(l.title || l.url) +
            '</a></p>'
        );
      });
      (c.images || []).forEach(function (img) {
        html.push(
          '<figure class="kn-figure"><img class="kn-img" src="/kn-media/' +
            encodeURIComponent(img.file) +
            '" alt="' +
            esc(img.caption || c.name) +
            '" loading="lazy"><figcaption>' +
            esc(img.caption || '') +
            '</figcaption></figure>'
        );
      });
      html.push('</div>');
    }

    html.push(
      '<div class="modal-section"><h4>' +
        icon('layers', 'icon-xs') +
        ' 继续生长</h4><p class="modal-text muted">「继续衍生」会从内置图谱展开关联概念；「AI 深化」需要先在「AI 设置」里配置接口。展开的内容会追加到容器里，不会删除已有笔记。</p><div class="guide-actions"><select id="kn-expand-depth" aria-label="展开层数"><option value="1">展开 1 层</option><option value="2">深度展开 2 层</option></select><button type="button" class="btn btn-ghost btn-sm" data-kn-expand data-kn-id="' +
        esc(c.id) +
        '"' +
        (state.readonly || ui.knBusy ? ' disabled' : '') +
        '>' +
        icon('layers') +
        ' 继续衍生</button><button type="button" class="btn btn-ghost btn-sm" data-kn-ai data-kn-id="' +
        esc(c.id) +
        '"' +
        (state.readonly || ui.knBusy || !ai.configured ? ' disabled' : '') +
        '>' +
        icon('spark') +
        ' AI 深化' +
        (ai.configured ? '' : '（未配置）') +
        '</button><button type="button" class="btn btn-danger btn-sm" data-kn-remove data-kn-id="' +
        esc(c.id) +
        '"' +
        (state.readonly || ui.knBusy ? ' disabled' : '') +
        '>' +
        icon('x') +
        ' 移除概念</button>' +
        (ui.knBusy ? '<span class="hint">正在请求 AI，请稍候…</span>' : '') +
        '</div></div>'
    );
    html.push(
      '<div class="modal-actions"><button type="button" class="btn btn-ghost" data-close-modal>关闭</button>' +
        (c.kb
          ? '<a class="btn btn-primary" href="' +
            viewHref('kb', c.kb) +
            '" target="_blank" rel="noopener">' +
            icon('book') +
            ' 打开配套章节</a>'
          : '') +
        '</div>'
    );
    html.push('</div></div>');
    root.innerHTML = html.join('');
    document.body.style.overflow = 'hidden';
    if (focus) {
      requestAnimationFrame(function () {
        var close = root.querySelector('.modal-close');
        if (close) close.focus();
      });
    }
  }

  function openKnConcept(id) {
    ui.modalDay = null;
    ui.knConceptId = id;
    renderModal(true);
  }

  // ------------------------------------------------------------------ modal
  function renderModal(focus) {
    var root = $('#modal-root');
    if (!root) return;
    if (!ui.modalDay && !ui.knConceptId) {
      root.innerHTML = '';
      document.body.style.overflow = '';
      return;
    }
    if (ui.knConceptId) {
      renderKnModal(root, focus);
      return;
    }
    var day = dayByNo(ui.modalDay);
    if (!day) {
      ui.modalDay = null;
      root.innerHTML = '';
      document.body.style.overflow = '';
      return;
    }
    var week = weekByNo(day.week);
    var ds = dayState(day.day);
    var done = dayComplete(day.day);
    var tasksHtml = TASKS.map(function (t) {
      var desc = t === 'read' ? day.read.length + ' 份材料' : t === 'practice' ? '约 50 分钟动手任务' : '约 20 分钟复盘';
      return (
        '<div class="modal-task">' +
        taskCheck(day.day, t, !!ds.tasks[t]) +
        '<div><div class="modal-task-title">' +
        TASK_LABELS[t] +
        (ds.tasks[t] ? ' · 已完成' : '') +
        '</div><div class="modal-task-desc">' +
        desc +
        '</div></div></div>'
      );
    }).join('');

    var html = [];
    html.push('<div class="modal-backdrop" data-close-backdrop><div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">');
    html.push('<button type="button" class="icon-btn modal-close" aria-label="关闭">' + icon('x') + '</button>');
    html.push('<div class="modal-kicker">' + esc(day.phase) + ' · 第 ' + week.week + ' 周</div>');
    html.push('<h2 class="modal-title" id="modal-title">第 ' + day.day + ' 天 · ' + esc(day.title) + '</h2>');
    html.push('<p class="modal-focus">' + esc(day.focus) + '</p>');
    html.push(
      '<div class="profile-row"><span class="chip">' +
        (done ? '已完成' : '未完成') +
        '</span><span class="chip">预计 ' +
        state.data.meta.daily_minutes +
        ' 分钟</span>' +
        (ds.completed_at ? '<span class="chip">打卡 ' + esc(ds.completed_at) + '</span>' : '') +
        '</div>'
    );

    html.push('<div class="modal-section"><h4>' + icon('circle-check', 'icon-xs') + ' 今日三件事</h4>' + tasksHtml + '</div>');
    html.push('<div class="modal-section"><h4>' + icon('book', 'icon-xs') + ' 精读材料</h4>' + readListHtml(day) + '</div>');
    html.push(
      '<div class="modal-section"><h4>' +
        icon('pen', 'icon-xs') +
        ' 动手任务</h4><p class="modal-text">' +
        esc(day.practice) +
        '</p><p class="modal-text" style="margin-top:8px"><strong>交付物：</strong>' +
        esc(day.output) +
        '</p></div>'
    );
    html.push('<div class="modal-section"><h4>' + icon('target', 'icon-xs') + ' 自测</h4>' + renderQuiz(day, ds) + '</div>');
    // remove card styling inside modal? renderQuiz adds .card; acceptable.
    html.push(
      '<div class="modal-section"><h4>' +
        icon('spark', 'icon-xs') +
        ' 费曼题</h4><p class="modal-text"><strong>' +
        esc(day.feynman) +
        '</strong></p>' +
        (ds.feynman ? '<p class="modal-quote accent">' + esc(ds.feynman) + '</p>' : '<p class="modal-text muted" style="margin-top:8px">还没有写下回答。</p>') +
        '</div>'
    );
    html.push(
      '<div class="modal-section"><h4>' +
        icon('edit', 'icon-xs') +
        ' 复盘与笔记</h4><p class="modal-text"><strong>复盘提示：</strong>' +
        esc(day.review_prompt) +
        '</p>' +
        (ds.note ? '<p class="modal-quote">' + esc(ds.note) + '</p>' : '<p class="modal-text muted" style="margin-top:8px">还没有笔记。</p>') +
        '</div>'
    );
    html.push(
      '<div class="modal-actions"><button type="button" class="btn btn-ghost" data-close-modal>关闭</button><button type="button" class="btn btn-primary" data-continue>回到今日学习 ' +
        icon('arrow-right') +
        '</button></div>'
    );
    html.push('</div></div>');
    root.innerHTML = html.join('');
    document.body.style.overflow = 'hidden';
    if (focus) {
      requestAnimationFrame(function () {
        var close = root.querySelector('.modal-close');
        if (close) close.focus();
      });
    }
  }

  function openModal(n) {
    ui.knConceptId = null;
    ui.modalDay = clamp(Number(n), 1, 84);
    renderModal(true);
  }

  function closeModal() {
    ui.modalDay = null;
    ui.knConceptId = null;
    renderModal(false);
  }

  // ------------------------------------------------------------------ chrome
  function renderChrome() {
    var st = state.data.stats;
    var title = VIEW_TITLES[ui.view] || '今日学习';
    $('#view-title').textContent = title;
    var kicker = 'AI 学习台';
    if (ui.view === 'today') kicker = allComplete() ? '84 天 · 已完成' : '第 ' + currentDay() + ' 天 / 84';
    else if (ui.view === 'roadmap') kicker = '12 周 · 84 天';
    else if (ui.view === 'knowledge') kicker = '原文 + 个人笔记';
    else if (ui.view === 'vault') kicker = '概念卡片 · 自动关联';
    else if (ui.view === 'stats') kicker = '进度与复盘';
    else if (ui.view === 'guide') kicker = '如何用好这套系统';
    $('#view-kicker').textContent = kicker;
    $('#date-pill').textContent = state.data.today_cn;
    $('#streak-text').textContent = '连续 ' + st.streak + ' 天';
    $('#side-day').textContent = st.all_complete ? '全部完成' : '第 ' + st.current_day + ' 天 / 84';
    $('#side-done').textContent = st.completed_days + ' / 84 天';
    $('#side-streak').textContent = '连续 ' + st.streak + ' 天';
    $('#side-bar').style.width = Math.round((st.completed_days / 84) * 100) + '%';
    $$('[data-nav]').forEach(function (a) {
      var active = a.dataset.nav === ui.view;
      a.classList.toggle('active', active);
      if (active) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    var banner = $('#readonly-banner');
    if (banner) banner.hidden = !state.readonly;
    document.title = title + ' · AI 学习台';
  }

  function render() {
    if (!state.data) return;
    renderChrome();
    var viewEl = $('#view');
    var html = '';
    if (ui.view === 'today') html = renderToday();
    else if (ui.view === 'roadmap') html = renderRoadmap();
    else if (ui.view === 'knowledge') html = renderKnowledge();
    else if (ui.view === 'vault') html = renderVault();
    else if (ui.view === 'stats') html = renderStats();
    else if (ui.view === 'guide') html = renderGuide();
    else html = renderToday();
    viewEl.innerHTML = html;
    renderModal(false);
    if (ui.focusSearch) {
      var input = $('#search-input');
      if (input) {
        input.focus();
        try {
          input.setSelectionRange(input.value.length, input.value.length);
        } catch (e) {}
      }
      ui.focusSearch = false;
    }
  }

  // ------------------------------------------------------------------ fatal / retry
  function showFatal(err) {
    var viewEl = $('#view');
    viewEl.innerHTML =
      '<div class="card fatal"><h2>学习台暂时打不开</h2><p>无法读取学习数据：' +
      esc((err && err.message) || '未知错误') +
      '。请确认工作区里的「启动学习看板.bat」已启动，或者先运行 <code>python tools/study.py build</code>。</p><button type="button" class="btn btn-primary" data-retry>' +
      icon('refresh') +
      ' 重试</button></div>';
  }

  // ------------------------------------------------------------------ theme
  function currentTheme() {
    var explicit = document.documentElement.dataset.theme;
    if (explicit) return explicit;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function toggleTheme() {
    var next = currentTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem('study.theme', next);
    } catch (e) {}
  }

  function initTheme() {
    try {
      var t = localStorage.getItem('study.theme');
      if (t === 'light' || t === 'dark') document.documentElement.dataset.theme = t;
    } catch (e) {}
  }

  // ------------------------------------------------------------------ sidebar
  function openSidebar() {
    $('#sidebar').classList.add('open');
    $('#scrim').classList.add('show');
    var btn = $('#menu-btn');
    if (btn) btn.setAttribute('aria-expanded', 'true');
  }

  function closeSidebar() {
    $('#sidebar').classList.remove('open');
    $('#scrim').classList.remove('show');
    var btn = $('#menu-btn');
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }

  // ------------------------------------------------------------------ events
  async function handleComplete(dayNo) {
    var stateBefore = await act({ action: 'complete_day', day: dayNo });
    if (stateBefore) {
      toast('第 ' + dayNo + ' 天完成，打卡已记录');
    }
  }

  async function handleKnAi(id) {
    if (ui.knBusy) return;
    ui.knBusy = true;
    render();
    toast('AI 正在深化，请稍候…');
    try {
      await knAct({ action: 'kn_ai_expand', id: id });
    } finally {
      ui.knBusy = false;
      render();
    }
  }

  async function submitKnAdd() {
    var input = document.getElementById('kn-add-input');
    var noteEl = document.getElementById('kn-add-note');
    var name = input ? input.value.trim() : ui.knAddName || '';
    var note = noteEl ? noteEl.value.trim() : ui.knAddNote || '';
    var auto = ui.knAuto !== false;
    var depth = Number(ui.knDepth) || 1;
    if (ui.knPendingImage) {
      var img = ui.knPendingImage;
      ui.knBusy = true;
      render();
      toast('正在保存图片并生成知识点…');
      var rImg = await knAct({
        action: 'kn_add_image',
        data: img.dataUrl,
        filename: img.filename || '',
        mime: img.type || '',
        name: name,
        note: note,
        auto_expand: auto,
        depth: depth
      });
      ui.knBusy = false;
      if (rImg) {
        ui.knPendingImage = null;
        ui.knAddName = '';
        ui.knAddNote = '';
      }
      render();
      return;
    }
    if (!name) {
      toast('请先输入一个概念名，或粘贴一条链接');
      if (input) input.focus();
      return;
    }
    ui.knBusy = true;
    render();
    toast('正在放入容器…');
    var r = await knAct({ action: 'kn_add', name: name, note: note, auto_expand: auto, depth: depth });
    ui.knBusy = false;
    if (r) {
      ui.knAddName = '';
      ui.knAddNote = '';
    }
    render();
  }

  function readKnImageFile(file) {
    if (!file || !/^image\//.test(file.type || '')) {
      toast('请选择图片文件（PNG / JPG / WEBP / GIF）');
      return;
    }
    if (file.size > 6 * 1024 * 1024) {
      toast('图片超过 6MB，请先压缩后再放入');
      return;
    }
    var reader = new FileReader();
    reader.onload = function () {
      ui.knPendingImage = {
        dataUrl: String(reader.result || ''),
        filename: file.name || 'image',
        type: file.type || 'image/png',
        size: file.size || 0
      };
      var stem = String(file.name || '').replace(/\.[^.]+$/, '');
      if (!ui.knAddName && stem && !/^(image|img|blob|clipboard|paste|screenshot)$/i.test(stem)) {
        ui.knAddName = stem.slice(0, 60);
      }
      render();
      toast('图片已就绪：确认名称后点「放入图片并生成知识点」');
    };
    reader.onerror = function () {
      toast('读取图片失败，请重试');
    };
    reader.readAsDataURL(file);
  }

  function handleKnImageFile(input) {
    if (!input || !input.files || !input.files.length) return;
    readKnImageFile(input.files[0]);
    try {
      input.value = '';
    } catch (e) {}
  }

  function handleKnPaste(e) {
    if (ui.view !== 'vault') return;
    var cd = e.clipboardData;
    if (!cd) return;
    var items = cd.items || [];
    for (var i = 0; i < items.length; i++) {
      if (items[i].type && items[i].type.indexOf('image/') === 0) {
        var file = items[i].getAsFile();
        if (file) {
          e.preventDefault();
          readKnImageFile(file);
          return;
        }
      }
    }
  }

  function handleKnDragOver(e) {
    if (ui.view !== 'vault') return;
    var card = e.target && e.target.closest ? e.target.closest('.kn-add-card') : null;
    if (!card) return;
    e.preventDefault();
    card.classList.add('is-dragover');
  }

  function handleKnDragLeave(e) {
    if (ui.view !== 'vault') return;
    var card = e.target && e.target.closest ? e.target.closest('.kn-add-card') : null;
    if (card) card.classList.remove('is-dragover');
  }

  function handleKnDrop(e) {
    if (ui.view !== 'vault') return;
    var card = e.target && e.target.closest ? e.target.closest('.kn-add-card') : null;
    if (!card) return;
    e.preventDefault();
    card.classList.remove('is-dragover');
    var files = e.dataTransfer && e.dataTransfer.files;
    if (!files || !files.length) return;
    for (var i = 0; i < files.length; i++) {
      if (/^image\//.test(files[i].type || '')) {
        readKnImageFile(files[i]);
        return;
      }
    }
    toast('请拖入图片文件（PNG / JPG / WEBP / GIF）');
  }

  function submitKnFilter() {
    var el = document.getElementById('kn-search');
    ui.knQuery = el ? el.value.trim() : '';
    render();
  }

  async function submitKnAi(form) {
    function val(name) {
      return form.elements[name] ? form.elements[name].value.trim() : '';
    }
    await knAct({
      action: 'kn_ai_config',
      base_url: val('base_url'),
      model: val('model'),
      api_key: val('api_key')
    });
  }

  function handleClick(e) {
    var t = e.target;

    var themeBtn = t.closest('[data-theme-toggle]');
    if (themeBtn) {
      toggleTheme();
      return;
    }

    var menu = t.closest('#menu-btn');
    if (menu) {
      if ($('#sidebar').classList.contains('open')) closeSidebar();
      else openSidebar();
      return;
    }
    if (t.closest('#scrim') || t.closest('#sidebar-close')) {
      closeSidebar();
      return;
    }
    var nav = t.closest('[data-nav]');
    if (nav) {
      closeSidebar();
      if (nav.dataset.nav === ui.view) {
        if (nav.dataset.nav === 'today') ui.justCompletedDay = null;
        ui.modalDay = null;
        ui.knConceptId = null;
        render();
      }
      return;
    }

    if (t.matches('[data-close-backdrop]')) {
      closeModal();
      return;
    }
    if (t.closest('.modal-close') || t.closest('[data-close-modal]')) {
      closeModal();
      return;
    }

    var cont = t.closest('[data-continue]');
    if (cont) {
      if (allComplete()) {
        ui.justCompletedDay = null;
        closeModal();
        location.hash = '#/stats';
        return;
      }
      // In the modal, "回到今日学习" should simply close and show the current day.
      if (ui.modalDay) {
        ui.modalDay = null;
        ui.justCompletedDay = null;
        render();
        window.scrollTo({ top: 0, behavior: 'smooth' });
        return;
      }
      ui.justCompletedDay = null;
      render();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      return;
    }

    var completeBtn = t.closest('[data-complete-day]');
    if (completeBtn) {
      handleComplete(Number(completeBtn.dataset.day));
      return;
    }

    var toggle = t.closest('[data-toggle-task]');
    if (toggle) {
      act({
        action: 'toggle_task',
        day: Number(toggle.dataset.day),
        task: toggle.dataset.task
      });
      return;
    }

    var qopt = t.closest('[data-quiz-choice]');
    if (qopt) {
      act({
        action: 'answer_quiz',
        day: Number(qopt.dataset.day),
        choice: Number(qopt.dataset.choice)
      });
      return;
    }

    var resetQuiz = t.closest('[data-reset-quiz]');
    if (resetQuiz) {
      act({ action: 'reset_quiz', day: Number(resetQuiz.dataset.day) });
      return;
    }

    var openDay = t.closest('[data-open-day]');
    if (openDay) {
      openModal(Number(openDay.dataset.openDay));
      return;
    }

    var knOpen = t.closest('[data-kn-open]');
    if (knOpen) {
      openKnConcept(knOpen.dataset.knOpen);
      return;
    }

    var knCat = t.closest('[data-kn-cat]');
    if (knCat) {
      ui.knCategory = knCat.dataset.knCat;
      render();
      return;
    }

    var knViewToggle = t.closest('[data-kn-view-toggle]');
    if (knViewToggle) {
      ui.knView = ui.knView === 'mind' ? 'cards' : 'mind';
      render();
      return;
    }

    var knPickImage = t.closest('[data-kn-pick-image]');
    if (knPickImage) {
      var knFileInput = $('#kn-image-file');
      if (knFileInput) knFileInput.click();
      return;
    }

    var knClearImage = t.closest('[data-kn-clear-image]');
    if (knClearImage) {
      ui.knPendingImage = null;
      render();
      return;
    }

    var knMindNode = t.closest('[data-kn-mind-node]');
    if (knMindNode) {
      ui.knMindRoot = knMindNode.dataset.knMindNode;
      render();
      return;
    }

    var knOpenRoot = t.closest('[data-kn-open-root]');
    if (knOpenRoot) {
      openKnConcept(knOpenRoot.dataset.knOpenRoot);
      return;
    }

    var knToggleAi = t.closest('[data-kn-toggle-ai]');
    if (knToggleAi) {
      ui.knShowAi = !ui.knShowAi;
      render();
      if (ui.knShowAi) {
        var panel = document.getElementById('kn-ai-panel');
        if (panel && panel.scrollIntoView) panel.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
      return;
    }

    var knAiClear = t.closest('[data-kn-ai-clear]');
    if (knAiClear) {
      knAct({ action: 'kn_ai_clear' });
      return;
    }

    var knSave = t.closest('[data-kn-save-note]');
    if (knSave) {
      var noteEl = $('#kn-note');
      knAct({ action: 'kn_set_note', id: knSave.dataset.knId, note: noteEl ? noteEl.value : '' });
      return;
    }

    var knMastery = t.closest('[data-kn-mastery]');
    if (knMastery) {
      knAct({
        action: 'kn_set_mastery',
        id: knMastery.dataset.knId,
        level: Number(knMastery.dataset.knMastery)
      });
      return;
    }

    var knExpand = t.closest('[data-kn-expand]');
    if (knExpand) {
      var depthEl = $('#kn-expand-depth');
      knAct({
        action: 'kn_expand',
        id: knExpand.dataset.knId,
        depth: depthEl ? Number(depthEl.value) : 1
      });
      return;
    }

    var knAiBtn = t.closest('[data-kn-ai]');
    if (knAiBtn) {
      handleKnAi(knAiBtn.dataset.knId);
      return;
    }

    var knRemove = t.closest('[data-kn-remove]');
    if (knRemove) {
      if (window.confirm('确定要从知识容器中移除这个概念吗？与它相关的关联也会一起移除（知识库笔记和原文不受影响）。')) {
        knAct({ action: 'kn_remove', id: knRemove.dataset.knId });
      }
      return;
    }

    var knSuggest = t.closest('[data-kn-suggest]');
    if (knSuggest) {
      var knInput = $('#kn-add-input');
      if (knInput) {
        knInput.value = knSuggest.dataset.knSuggest;
        knInput.focus();
      }
      ui.knAddName = knSuggest.dataset.knSuggest;
      return;
    }

    var knSearchClear = t.closest('[data-kn-search-clear]');
    if (knSearchClear) {
      ui.knQuery = '';
      render();
      return;
    }

    var clearSearch = t.closest('[data-search-clear]');
    if (clearSearch) {
      ui.searchQuery = '';
      ui.searchResults = null;
      ui.searchLoading = false;
      render();
      return;
    }

    var tag = t.closest('[data-search-tag]');
    if (tag) {
      doSearch(tag.dataset.searchTag);
      return;
    }

    var reset = t.closest('[data-reset-progress]');
    if (reset) {
      if (window.confirm('确定要清空 84 天的打卡、自测、费曼回答和笔记吗？此操作不可撤销。')) {
        act({ action: 'reset_progress' }).then(function (ok) {
          if (ok) {
            ui.justCompletedDay = null;
            ui.modalDay = null;
            ui.knConceptId = null;
            ui.view = 'today';
            if (location.hash !== '#/today') {
              try {
                history.replaceState(null, '', '#/today');
              } catch (e) {
                location.hash = '#/today';
              }
            }
            render();
            window.scrollTo(0, 0);
            toast('进度已重置，回到第 1 天');
          }
        });
      }
      return;
    }

    var retry = t.closest('[data-retry]');
    if (retry) {
      init();
      return;
    }
  }

  function handleInput(e) {
    var et = e.target;
    if (et && et.id === 'kn-add-input') {
      ui.knAddName = et.value;
      return;
    }
    if (et && et.id === 'kn-add-note') {
      ui.knAddNote = et.value;
      return;
    }
    var ta = e.target.closest('textarea[data-autosave]');
    if (ta) onAutosaveInput(ta);
  }

  async function handleChange(e) {
    var et = e.target;
    if (et && et.id === 'kn-image-file') {
      handleKnImageFile(et);
      return;
    }
    if (et && et.id === 'kn-mind-root') {
      ui.knMindRoot = et.value;
      render();
      return;
    }
    if (et && et.id === 'kn-cat-change') {
      await knAct({ action: 'kn_edit', id: et.getAttribute('data-kn-id'), patch: { category: et.value } });
      return;
    }
    if (et && et.id === 'kn-auto') {
      ui.knAuto = !!et.checked;
      return;
    }
    if (et && et.id === 'kn-depth') {
      ui.knDepth = Number(et.value) || 1;
      return;
    }
    var input = e.target.closest('#minutes-input');
    if (!input) return;
    var dayNo = displayedDayNo();
    var raw = input.value.trim();
    var minutes = raw === '' ? 0 : Number(raw);
    if (isNaN(minutes) || minutes < 0) {
      toast('请输入有效的分钟数');
      return;
    }
    var saved = await act({ action: 'set_minutes', day: dayNo, minutes: minutes }, { silent: true });
    if (saved) {
      var ds = ensureLocalDay(dayNo);
      ds.minutes = minutes || null;
      toast(minutes ? '已记录今日用时 ' + minutes + ' 分钟' : '已清空今日用时');
    }
  }

  function handleSubmit(e) {
    if (!e.target) return;
    if (e.target.id === 'search-form') {
      e.preventDefault();
      var input = $('#search-input');
      doSearch(input ? input.value.trim() : '');
      return;
    }
    if (e.target.id === 'kn-add-form') {
      e.preventDefault();
      submitKnAdd();
      return;
    }
    if (e.target.id === 'kn-filter-form') {
      e.preventDefault();
      submitKnFilter();
      return;
    }
    if (e.target.id === 'kn-ai-form') {
      e.preventDefault();
      submitKnAi(e.target);
    }
  }

  function handleKeydown(e) {
    if (e.key === 'Escape' && (ui.modalDay || ui.knConceptId)) {
      closeModal();
      return;
    }
    if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.closest) {
      var mindNode = e.target.closest('[data-kn-mind-node]');
      if (mindNode) {
        e.preventDefault();
        ui.knMindRoot = mindNode.dataset.knMindNode;
        render();
      }
    }
  }

  function handleHash() {
    var v = parseHash();
    if (v === ui.view) return;
    ui.view = v;
    ui.justCompletedDay = null;
    ui.modalDay = null;
    ui.knConceptId = null;
    closeSidebar();
    render();
    window.scrollTo(0, 0);
  }

  function bind() {
    document.addEventListener('click', handleClick);
    document.addEventListener('input', handleInput);
    document.addEventListener('change', handleChange);
    document.addEventListener('submit', handleSubmit);
    document.addEventListener('keydown', handleKeydown);
    document.addEventListener('paste', handleKnPaste);
    document.addEventListener('dragover', handleKnDragOver);
    document.addEventListener('dragleave', handleKnDragLeave);
    document.addEventListener('drop', handleKnDrop);
    window.addEventListener('hashchange', handleHash);
  }

  async function init() {
    initTheme();
    try {
      await loadData();
    } catch (err) {
      showFatal(err);
      return;
    }
    ui.view = parseHash();
    render();
    window.scrollTo(0, 0);
  }

  bind();
  init();
})();
