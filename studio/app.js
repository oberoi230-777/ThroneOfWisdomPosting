(() => {
  'use strict';
  const STORAGE_KEY = 'throne-of-wisdom.workspace.v1';
  const $ = (id) => document.getElementById(id);
  const escapeHTML = (value) => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;');
  const seedDates = { midnight: '2026-12-19', return: '2026-12-20', 'one-word': '2026-12-30' };
  const starterChecklist = [
    { label: 'Copy shaped and proofed', done: true },
    { label: 'Artwork reviewed', done: true },
    { label: 'Alt text checked', done: true },
    { label: 'Caption and tags ready', done: true },
    { label: 'Schedule confirmed', done: false },
  ];
  const seedPosts = () => window.DECKS.map((deck) => ({
    id: deck.id,
    title: deck.title,
    theme: deck.topic,
    style: deck.style,
    need: deck.need,
    date: seedDates[deck.id] || '',
    status: 'Ready',
    caption: deck.caption,
    question: deck.question,
    hashtags: [...deck.hashtags],
    animation: deck.animation,
    slides: deck.slides.map((slide, index) => ({
      headline: slide.heading,
      support: index === 0 ? slide.body : '',
      body: index === 0 ? '' : slide.body,
      prompt: `${deck.style}: ${slide.alt}`,
      alt: slide.alt,
      image: `../assets/carousels/${deck.slug}/slide-${String(index + 1).padStart(2, '0')}.png`,
    })),
    checklist: starterChecklist.map((item) => ({ ...item })),
  }));

  let posts;
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    posts = Array.isArray(saved?.posts) ? saved.posts : seedPosts();
  } catch { posts = seedPosts(); }
  let activeView = 'overview';
  let activePostId = null;
  let activeSlide = 0;
  let filterStatus = 'All';
  let searchTerm = '';
  let libraryTab = 'slides';
  let calendarDate = new Date();
  calendarDate = new Date(calendarDate.getFullYear(), calendarDate.getMonth(), 1);
  let previewVersion = 0;
  let toastTimer;

  const postById = (id) => posts.find((post) => post.id === id);
  const statusSlug = (status) => String(status || 'Idea').toLowerCase().replaceAll(' ', '-');
  const activePosts = () => posts.filter((post) => post.status !== 'Archived');
  const prettyDate = (value, options = { month: 'short', day: 'numeric', year: 'numeric' }) => value
    ? new Intl.DateTimeFormat('en', options).format(new Date(`${value}T12:00:00`))
    : 'No date set';
  const localDateString = (date) => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  const assetFor = (post, index, ext = 'png') => post.slides?.[index]?.image?.replace(/\.png$/, `.${ext}`) || '';
  const coverFor = (post) => ({
    midnight: '../assets/carousel-art/01-midnight-replay-cover.png',
    return: '../assets/carousel-art/02-the-return-cover.png',
    'one-word': '../assets/carousel-art/03-one-word-year-cover.png',
  })[post.id] || '';
  const postArt = (post) => coverFor(post) || post.slides?.[0]?.image || '';
  const tagsFor = (post) => Array.isArray(post.hashtags) ? post.hashtags : [];

  function announce(message) {
    const toast = $('toast');
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 2400);
  }
  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      announce(`${label} copied`);
    } catch {
      const helper = document.createElement('textarea');
      helper.value = text;
      helper.style.position = 'fixed'; helper.style.opacity = '0';
      document.body.appendChild(helper); helper.select();
      const copied = document.execCommand('copy'); helper.remove();
      announce(copied ? `${label} copied` : 'Clipboard unavailable — select and copy the text.');
    }
  }
  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ version: 1, posts }));
      $('save-time').textContent = 'Saved just now';
      $('editor-save').innerHTML = '<i></i> Saved locally';
    } catch {
      $('save-time').textContent = 'Storage full — export a backup';
    }
  }
  function setView(view) {
    activeView = view;
    document.querySelectorAll('.view').forEach((section) => section.classList.toggle('is-visible', section.id === `view-${view}`));
    document.querySelectorAll('.nav-link').forEach((button) => button.classList.toggle('is-active', button.dataset.view === view));
    $('crumb-current').textContent = view === 'editor'
      ? (postById(activePostId)?.title || 'Post editor')
      : ({ overview: 'Overview', posts: 'All posts', calendar: 'Calendar', library: 'Asset library' }[view] || view);
    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (view === 'overview') renderOverview();
    if (view === 'posts') renderPosts();
    if (view === 'calendar') renderCalendar();
    if (view === 'library') renderLibrary();
  }
  function openEditor(id) {
    if (!postById(id)) return;
    activePostId = id;
    activeSlide = 0;
    setView('editor');
    fillEditor();
  }

  function makePostCard(post) {
    const art = postArt(post);
    return `<article class="post-card">
      <button class="post-card-image" data-open-post="${escapeHTML(post.id)}" aria-label="Open ${escapeHTML(post.title)}">${art ? `<img src="${escapeHTML(art)}" alt="" loading="lazy">` : '<div class="art-placeholder"><span>✳</span></div>'}<span class="slide-count">${post.slides?.length || 0} SLIDES</span></button>
      <div class="post-card-copy"><div class="post-card-meta"><span class="status-pill status-${statusSlug(post.status)}">${escapeHTML(post.status || 'Idea')}</span><span>${escapeHTML(post.date ? prettyDate(post.date, { month: 'short', day: 'numeric' }) : 'TBD')}</span></div>
      <h3><button data-open-post="${escapeHTML(post.id)}">${escapeHTML(post.title || 'Untitled carousel')}</button></h3><p>${escapeHTML(post.theme || 'No theme set')}</p>
      <div class="post-card-bottom"><span>${escapeHTML(post.style || 'Visual direction not set')}</span><button class="card-edit" data-open-post="${escapeHTML(post.id)}" aria-label="Edit ${escapeHTML(post.title)}">↗</button></div></div></article>`;
  }

  function renderOverview() {
    const active = activePosts();
    const scheduled = active.filter((post) => post.date && post.status !== 'Published').sort((a, b) => a.date.localeCompare(b.date));
    const ready = active.filter((post) => ['Ready', 'Scheduled'].includes(post.status)).length;
    const published = active.filter((post) => post.status === 'Published').length;
    const drafts = active.filter((post) => ['Idea', 'Draft', 'In production'].includes(post.status)).length;
    $('post-count-nav').textContent = active.length;
    $('stats-grid').innerHTML = `
      <article class="stat-card"><span class="stat-icon">▤</span><span class="stat-label">TOTAL STORIES</span><strong>${active.length}</strong><small>Across all stages</small><i class="stat-orbit">✳</i></article>
      <article class="stat-card"><span class="stat-icon">◷</span><span class="stat-label">READY TO GO</span><strong>${ready}</strong><small>Reviewed and shaped</small><i class="stat-orbit">✳</i></article>
      <article class="stat-card"><span class="stat-icon">✎</span><span class="stat-label">IN THE WORKSHOP</span><strong>${drafts}</strong><small>Ideas and drafts</small><i class="stat-orbit">✳</i></article>
      <article class="stat-card"><span class="stat-icon">↗</span><span class="stat-label">PUBLISHED</span><strong>${published}</strong><small>Stories already shared</small><i class="stat-orbit">✳</i></article>`;
    $('upcoming-list').innerHTML = scheduled.length ? scheduled.slice(0, 4).map((post) => {
      const date = new Date(`${post.date}T12:00:00`);
      return `<button class="upcoming-row" data-open-post="${escapeHTML(post.id)}"><span class="upcoming-date"><strong>${date.getDate()}</strong><small>${new Intl.DateTimeFormat('en', { month: 'short' }).format(date).toUpperCase()}</small></span><span class="upcoming-copy"><strong>${escapeHTML(post.title)}</strong><small>${escapeHTML(post.theme || 'No theme')}</small></span><span class="status-pill status-${statusSlug(post.status)}">${escapeHTML(post.status)}</span><span class="row-arrow">↗</span></button>`;
    }).join('') : '<div class="empty-inline">Nothing scheduled yet. Give an idea a date and let it find its place.</div>';
    $('pulse-list').innerHTML = active.slice(0, 4).map((post) => {
      const checklist = post.checklist || starterChecklist;
      const done = checklist.filter((item) => item.done).length;
      const progress = checklist.length ? Math.round((done / checklist.length) * 100) : 0;
      return `<button class="pulse-row" data-open-post="${escapeHTML(post.id)}"><span class="pulse-title">${escapeHTML(post.title)}</span><span class="pulse-track"><i style="width:${progress}%"></i></span><span class="pulse-percent">${progress}%</span></button>`;
    }).join('');
    $('recent-grid').innerHTML = active.slice().reverse().slice(0, 3).map(makePostCard).join('') || '<div class="empty-inline">Your next story starts with one small idea.</div>';
  }

  function renderFilters() {
    const filters = ['All', 'Idea', 'Draft', 'In production', 'Ready', 'Scheduled', 'Published', 'Archived'];
    $('status-filters').innerHTML = filters.map((status) => `<button class="filter-pill ${status === filterStatus ? 'is-active' : ''}" data-filter="${escapeHTML(status)}">${escapeHTML(status)}${status === 'All' ? ` <span>${activePosts().length}</span>` : ''}</button>`).join('');
    $('status-filters').querySelectorAll('[data-filter]').forEach((button) => { button.onclick = () => { filterStatus = button.dataset.filter; renderPosts(); }; });
  }
  function renderPosts() {
    const visible = posts.filter((post) => filterStatus === 'All' ? post.status !== 'Archived' : post.status === filterStatus);
    const filtered = visible.filter((post) => `${post.title} ${post.theme} ${post.caption}`.toLowerCase().includes(searchTerm.toLowerCase()));
    $('result-count').textContent = `${filtered.length} ${filtered.length === 1 ? 'story' : 'stories'}`;
    $('post-grid').innerHTML = filtered.map(makePostCard).join('');
    $('posts-empty').hidden = filtered.length > 0;
    $('post-count-nav').textContent = activePosts().length;
    renderFilters();
  }

  function renderCalendar() {
    const year = calendarDate.getFullYear(); const month = calendarDate.getMonth();
    $('calendar-month').textContent = new Intl.DateTimeFormat('en', { month: 'long', year: 'numeric' }).format(calendarDate);
    const first = new Date(year, month, 1); const offset = (first.getDay() + 6) % 7;
    const start = new Date(year, month, 1 - offset); const cells = [];
    for (let index = 0; index < 42; index += 1) {
      const date = new Date(start); date.setDate(start.getDate() + index);
      const iso = localDateString(date);
      const entries = posts.filter((post) => post.date === iso && post.status !== 'Archived');
      cells.push(`<div class="calendar-day ${date.getMonth() !== month ? 'is-outside' : ''} ${iso === localDateString(new Date()) ? 'is-today' : ''}"><span class="day-number">${date.getDate()}</span>${entries.slice(0, 2).map((post) => `<button class="calendar-event" data-open-post="${escapeHTML(post.id)}"><i></i>${escapeHTML(post.title)}</button>`).join('')}${entries.length > 2 ? `<small class="more-events">+${entries.length - 2} more</small>` : ''}</div>`);
    }
    $('calendar-grid').innerHTML = cells.join('');
    const horizon = posts.filter((post) => post.date && post.status !== 'Archived').sort((a, b) => a.date.localeCompare(b.date));
    $('agenda-count').textContent = `${horizon.length} PLANNED`;
    $('agenda-list').innerHTML = horizon.length ? horizon.map((post) => `<button class="agenda-row" data-open-post="${escapeHTML(post.id)}"><span class="agenda-date">${escapeHTML(prettyDate(post.date))}</span><span class="agenda-title">${escapeHTML(post.title)}</span><span class="status-pill status-${statusSlug(post.status)}">${escapeHTML(post.status)}</span><span class="row-arrow">↗</span></button>`).join('') : '<div class="empty-inline">No dates on the calendar. Add one to a post when it feels right.</div>';
  }

  function renderLibrary() {
    const slides = activePosts().flatMap((post) => post.slides.map((slide, index) => ({ post, slide, index }))).filter(({ slide }) => slide.image);
    const motionPosts = activePosts().filter((post) => post.animation && ['midnight', 'one-word'].includes(post.id));
    $('library-highlight').innerHTML = `<div class="library-hero-art"><img src="../assets/carousel-art/03-one-word-year-cover.png" alt="Selected spiral-nebula hero artwork"><div><p class="eyebrow">SIGNATURE ARTWORK</p><h2>Three stories.<br><em>Three visual worlds.</em></h2><p>Editable slide masters, print-ready PNGs and motion studies live alongside each post.</p></div></div>`;
    if (libraryTab === 'motion') {
      $('library-grid').innerHTML = `<div class="asset-grid">${motionPosts.map((post) => { const stem = post.id === 'midnight' ? 'chairs' : 'nebula'; return `<article class="asset-card motion-asset"><div class="motion-thumb"><img src="../assets/carousels/animations/${stem}-loop.gif" alt="${escapeHTML(post.title)} loop preview"></div><div class="asset-info"><span class="asset-type">ANIMATED LOOP</span><strong>${escapeHTML(post.title)}</strong><small>768 × 768 · 24 frames · GIF + MP4</small><div class="asset-links"><a href="../assets/carousels/animations/${stem}-base.png" download>Still PNG ↓</a><a href="../assets/carousels/animations/${stem}-loop.mp4" download>MP4 ↓</a></div></div></article>`; }).join('')}</div>`;
    } else {
      $('library-grid').innerHTML = `<div class="asset-grid">${slides.map(({ post, slide, index }) => `<article class="asset-card"><a class="asset-image" href="${escapeHTML(slide.image)}" target="_blank" rel="noreferrer"><img src="${escapeHTML(slide.image)}" alt="${escapeHTML(slide.alt)}" loading="lazy"><span>${String(index + 1).padStart(2, '0')}</span></a><div class="asset-info"><span class="asset-type">${escapeHTML(post.title.toUpperCase())}</span><strong>${escapeHTML(slide.headline)}</strong><small>1080 × 1350 · PNG · editable SVG</small><div class="asset-links"><a href="${escapeHTML(slide.image)}" download>PNG ↓</a><a href="${escapeHTML(slide.image.replace(/\.png$/, '.svg'))}" download>SVG ↓</a></div></div></article>`).join('')}</div>`;
    }
  }

  function fillEditor() {
    const post = postById(activePostId); if (!post) return;
    $('editor-title').textContent = post.title || 'Untitled carousel';
    $('editor-eyebrow').textContent = `${post.theme || 'NEW STORY'} · ${post.status || 'Idea'}`;
    $('crumb-current').textContent = post.title || 'Post editor'; $('post-id-label').textContent = post.id;
    $('field-title').value = post.title || ''; $('field-theme').value = post.theme || ''; $('field-style').value = post.style || '';
    $('field-need').value = post.need || ''; $('field-status').value = post.status || 'Idea'; $('field-date').value = post.date || '';
    $('field-question').value = post.question || ''; $('field-caption').value = post.caption || ''; $('field-hashtags').value = (post.hashtags || []).join(' ');
    renderSlideEditor(); renderChecklist(); renderPreview();
  }
  function renderSlideEditor() {
    const post = postById(activePostId); if (!post) return;
    if (!post.slides.length) post.slides.push({ headline: 'New slide', support: '', body: '', alt: '' });
    activeSlide = Math.max(0, Math.min(activeSlide, post.slides.length - 1));
    $('slide-rail').innerHTML = post.slides.map((slide, index) => `<button class="slide-rail-item ${index === activeSlide ? 'is-active' : ''}" data-slide-index="${index}"><span class="rail-number">${String(index + 1).padStart(2, '0')}</span><span class="rail-copy"><strong>${escapeHTML(slide.headline || 'Untitled slide')}</strong><small>${index === 0 ? 'HOOK' : index === post.slides.length - 1 ? 'CLOSE' : 'SLIDE'}</small></span></button>`).join('');
    $('slide-rail').querySelectorAll('[data-slide-index]').forEach((button) => { button.onclick = () => { activeSlide = Number(button.dataset.slideIndex); renderSlideEditor(); renderPreview(); }; });
    const slide = post.slides[activeSlide];
    $('slide-fields').innerHTML = `<div class="slide-fields-head"><div><span class="eyebrow">SLIDE ${String(activeSlide + 1).padStart(2, '0')} / ${String(post.slides.length).padStart(2, '0')}</span><h3>Edit the words</h3></div><button class="remove-slide" id="remove-slide" ${post.slides.length <= 1 ? 'disabled' : ''}>Remove</button></div>
      <label class="field"><span>Headline</span><textarea data-slide-field="headline" rows="2">${escapeHTML(slide.headline || '')}</textarea></label>
      <label class="field"><span>Support line</span><textarea data-slide-field="support" rows="2">${escapeHTML(slide.support || '')}</textarea></label>
      <label class="field"><span>Body copy</span><textarea data-slide-field="body" rows="7">${escapeHTML(slide.body || '')}</textarea></label>
      <label class="field"><span>Visual prompt / image direction</span><textarea data-slide-field="prompt" rows="4" placeholder="Describe the scene, composition, palette, and texture.">${escapeHTML(slide.prompt || '')}</textarea></label>
      <label class="field"><span>Accessibility description</span><textarea data-slide-field="alt" rows="3">${escapeHTML(slide.alt || '')}</textarea></label>
      <div class="slide-field-foot"><span>Copy autosaves as you type.</span><span><button class="small-copy" id="copy-slide-action">Copy slide text ↗</button><button class="small-copy" id="copy-prompt-action">Copy art prompt ↗</button></span></div>`;
    $('slide-fields').querySelectorAll('[data-slide-field]').forEach((input) => input.addEventListener('input', () => {
      slide[input.dataset.slideField] = input.value; save(); renderPreview();
      const railTitle = $('slide-rail').querySelector(`[data-slide-index="${activeSlide}"] strong`);
      if (railTitle) railTitle.textContent = slide.headline || 'Untitled slide';
    }));
    $('remove-slide').onclick = () => {
      if (post.slides.length <= 1) return;
      if (!confirm('Remove this slide from the workspace?')) return;
      post.slides.splice(activeSlide, 1); activeSlide = Math.max(0, activeSlide - 1); save(); renderSlideEditor(); renderPreview();
    };
    $('copy-slide-action').onclick = () => copyText(slideText(slide), `Slide ${activeSlide + 1}`);
    $('copy-prompt-action').onclick = () => copyText(slide.prompt || '', `Slide ${activeSlide + 1} art prompt`);
  }
  function renderChecklist() {
    const post = postById(activePostId); if (!post) return;
    post.checklist ||= starterChecklist.map((item) => ({ ...item }));
    const completed = post.checklist.filter((item) => item.done).length;
    $('checklist-progress').textContent = `${completed} / ${post.checklist.length} COMPLETE`;
    $('checklist-items').innerHTML = post.checklist.map((item, index) => `<label class="check-item ${item.done ? 'is-done' : ''}"><input type="checkbox" data-check="${index}" ${item.done ? 'checked' : ''}><span class="checkmark">✓</span><span>${escapeHTML(item.label)}</span></label>`).join('');
    $('checklist-items').querySelectorAll('[data-check]').forEach((input) => { input.onchange = () => { post.checklist[Number(input.dataset.check)].done = input.checked; save(); renderChecklist(); if (activeView !== 'editor') renderOverview(); }; });
  }
  function wrapCanvas(ctx, text, maxWidth) {
    const words = text.split(/\s+/); const lines = []; let line = '';
    for (const word of words) { const next = line ? `${line} ${word}` : word; if (ctx.measureText(next).width > maxWidth && line) { lines.push(line); line = word; } else line = next; }
    if (line) lines.push(line); return lines;
  }
  function renderCanvas(canvas, post, slideIndex) {
    const version = ++previewVersion; const slide = post.slides[slideIndex]; const ctx = canvas.getContext('2d');
    const width = 1080; const height = 1350; canvas.width = width; canvas.height = height;
    const draw = (image) => {
      if (version !== previewVersion) return;
      ctx.clearRect(0, 0, width, height);
      if (image) ctx.drawImage(image, 0, 0, width, height);
      else {
        const bg = ctx.createLinearGradient(0, 0, width, height); bg.addColorStop(0, '#0d111c'); bg.addColorStop(.62, '#181a23'); bg.addColorStop(1, '#090a0d');
        ctx.fillStyle = bg; ctx.fillRect(0, 0, width, height);
        ctx.save(); ctx.strokeStyle = 'rgba(218,182,117,.25)'; ctx.lineWidth = 1.4;
        for (let radius = 68; radius < 540; radius += 72) { ctx.beginPath(); ctx.ellipse(width * .72, height * .69, radius, radius * .44, 0, 0, Math.PI * 2); ctx.stroke(); }
        for (let dot = 0; dot < 190; dot += 1) { ctx.fillStyle = `rgba(238,233,223,${((dot % 5) + 1) / 23})`; ctx.fillRect((dot * 173) % width, (dot * 239) % height, 2, 2); }
        ctx.restore();
      }
      const veil = ctx.createLinearGradient(0, 0, 0, 870); veil.addColorStop(0, 'rgba(4,5,8,.99)'); veil.addColorStop(.78, 'rgba(4,5,8,.96)'); veil.addColorStop(1, 'rgba(4,5,8,.10)');
      ctx.fillStyle = veil; ctx.fillRect(0, 0, width, 870);
      ctx.textAlign = 'left'; ctx.fillStyle = '#F3EBDD'; ctx.font = '500 17px "Cormorant Garamond", Georgia, serif'; ctx.fillText('T H E   T H R O N E   O F   W I S D O M', 94, 86);
      ctx.font = '500 48px "Cormorant Garamond", Georgia, serif'; let y = 205;
      for (const line of wrapCanvas(ctx, slide.headline || 'Untitled slide', 900)) { ctx.fillText(line, 94, y); y += 60; }
      y += 10;
      if (slide.support) { ctx.font = '400 29px "Cormorant Garamond", Georgia, serif'; ctx.fillStyle = '#C7C0B5'; for (const line of wrapCanvas(ctx, slide.support, 880)) { ctx.fillText(line, 96, y); y += 40; } y += 12; }
      if (slide.body) { ctx.font = '400 28px "Cormorant Garamond", Georgia, serif'; ctx.fillStyle = '#F3EBDD'; for (const para of slide.body.split('\n')) { if (!para) { y += 18; continue; } for (const line of wrapCanvas(ctx, para, 890)) { ctx.fillText(line, 96, y); y += 41; } } }
      ctx.strokeStyle = 'rgba(243,235,221,.25)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(94, 1241); ctx.lineTo(986, 1241); ctx.stroke();
      ctx.fillStyle = 'rgba(243,235,221,.86)'; ctx.font = '400 17px "Cormorant Garamond", Georgia, serif'; ctx.fillText('@thethroneofwisdom', 94, 1284); ctx.textAlign = 'right'; ctx.fillText(`${String(slideIndex + 1).padStart(2, '0')} / ${String(post.slides.length).padStart(2, '0')}`, 986, 1284); ctx.textAlign = 'left';
    };
    const source = slideIndex === 0 ? coverFor(post) : slide.image;
    if (source) { const image = new Image(); image.onload = () => draw(image); image.onerror = () => draw(null); image.src = source; }
    else draw(null);
  }
  function renderPreview() {
    const post = postById(activePostId); if (!post) return;
    let canvas = $('preview-canvas');
    if (!canvas) { canvas = document.createElement('canvas'); canvas.id = 'preview-canvas'; $('editor-preview').replaceChildren(canvas); }
    canvas.setAttribute('aria-label', `Edited preview of slide ${activeSlide + 1}`);
    renderCanvas(canvas, post, activeSlide);
    $('preview-number').textContent = String(activeSlide + 1).padStart(2, '0');
    $('preview-download').onclick = (event) => {
      event.preventDefault();
      canvas.toBlob((blob) => {
        if (!blob) return;
        const link = document.createElement('a'); link.href = URL.createObjectURL(blob);
        link.download = `${(post.title || 'carousel').toLowerCase().replace(/[^a-z0-9]+/g, '-')}-slide-${String(activeSlide + 1).padStart(2, '0')}.png`;
        link.click(); URL.revokeObjectURL(link.href);
      }, 'image/png');
    };
  }
  function slideText(slide) { return [slide.headline, slide.support, slide.body].filter(Boolean).join('\n\n'); }
  function exportMarkdown(post) {
    let markdown = `# ${post.title}\n\n- **Theme:** ${post.theme || ''}\n- **Date:** ${post.date || 'TBD'}\n- **Status:** ${post.status || 'Idea'}\n- **Style:** ${post.style || ''}\n- **Audience need:** ${post.need || ''}\n\n`;
    post.slides.forEach((slide, index) => { markdown += `## Slide ${index + 1}\n\n**${slide.headline || ''}**\n\n${slide.support ? `${slide.support}\n\n` : ''}${slide.body || ''}\n\n**Art prompt:** ${slide.prompt || ''}\n\n**Alt:** ${slide.alt || ''}\n\n`; });
    markdown += `## Caption\n\n${post.caption || ''}\n\n**Question:** ${post.question || ''}\n\n**Hashtags:** ${tagsFor(post).join(' ')}\n`;
    const blob = new Blob([markdown], { type: 'text/markdown' }); const link = document.createElement('a');
    link.href = URL.createObjectURL(blob); link.download = `${(post.title || 'carousel').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.md`; link.click(); URL.revokeObjectURL(link.href);
  }
  function bindPostFields() {
    const mapping = { 'field-title': 'title', 'field-theme': 'theme', 'field-style': 'style', 'field-need': 'need', 'field-status': 'status', 'field-date': 'date', 'field-question': 'question', 'field-caption': 'caption' };
    Object.entries(mapping).forEach(([id, key]) => $(id).addEventListener('input', () => {
      const post = postById(activePostId); if (!post) return;
      post[key] = $(id).value;
      $('editor-title').textContent = post.title || 'Untitled carousel'; $('editor-eyebrow').textContent = `${post.theme || 'NEW STORY'} · ${post.status || 'Idea'}`; $('crumb-current').textContent = post.title || 'Post editor';
      save(); if (activeView === 'overview') renderOverview();
    }));
    $('field-hashtags').addEventListener('input', () => { const post = postById(activePostId); if (post) { post.hashtags = $('field-hashtags').value.split(/\s+/).filter(Boolean); save(); } });
  }
  function addPost(event) {
    event.preventDefault(); const title = $('new-title').value.trim(); if (!title) return;
    const id = `post-${Date.now().toString(36)}`;
    const slides = Array.from({ length: 5 }, (_, index) => ({ headline: index === 0 ? title : `Slide ${index + 1} headline`, support: index === 0 ? 'A quieter beginning.' : '', body: '', prompt: '', alt: 'Describe the key visual and summarize the slide text.' }));
    const post = { id, title, theme: $('new-theme').value.trim(), style: 'Midnight editorial · customize this direction', need: $('new-need').value.trim(), date: $('new-date').value, status: 'Idea', caption: 'Write your caption here.', question: 'What question will invite a thoughtful reply?', hashtags: ['#TheThroneOfWisdom'], animation: null, slides, checklist: starterChecklist.map((item) => ({ ...item, done: false })) };
    posts.unshift(post); save(); $('new-post-dialog').close(); $('new-post-form').reset(); openEditor(id);
  }
  function duplicatePost() {
    const post = postById(activePostId); if (!post) return;
    const copy = JSON.parse(JSON.stringify(post)); copy.id = `post-${Date.now().toString(36)}`; copy.title = `${post.title} — Copy`; copy.status = 'Draft'; copy.date = '';
    copy.slides = copy.slides.map((slide) => ({ ...slide, image: '' })); copy.checklist = starterChecklist.map((item) => ({ ...item, done: false }));
    posts.unshift(copy); save(); openEditor(copy.id); announce('A working copy is ready.');
  }
  function exportWorkspace() {
    const blob = new Blob([JSON.stringify({ version: 1, exportedAt: new Date().toISOString(), posts }, null, 2)], { type: 'application/json' });
    const link = document.createElement('a'); link.href = URL.createObjectURL(blob); link.download = 'throne-of-wisdom-workspace.json'; link.click(); URL.revokeObjectURL(link.href); announce('Workspace backup downloaded.');
  }
  function importWorkspace(file) {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result); const imported = Array.isArray(data) ? data : data.posts;
        if (!Array.isArray(imported) || imported.some((post) => !post || typeof post.title !== 'string' || !Array.isArray(post.slides))) throw new Error('Invalid workspace');
        if (!confirm(`Replace this browser workspace with ${imported.length} imported post(s)?`)) return;
        posts = imported; save(); setView('overview'); announce('Workspace imported.');
      } catch { announce('Could not read that workspace JSON.'); }
    };
    reader.readAsText(file);
  }

  // Navigation
  document.querySelectorAll('.nav-link').forEach((button) => { button.onclick = () => setView(button.dataset.view); });
  document.querySelectorAll('[data-goto]').forEach((button) => { button.onclick = () => setView(button.dataset.goto); });
  document.body.addEventListener('click', (event) => {
    const open = event.target.closest('[data-open-post]');
    if (open) { event.preventDefault(); openEditor(open.dataset.openPost); }
  });
  ['top-new', 'posts-new', 'calendar-new', 'sidebar-new', 'empty-new'].forEach((id) => { $(id).onclick = () => $('new-post-dialog').showModal(); });
  $('new-post-form').addEventListener('submit', addPost);
  $('editor-back').onclick = () => setView('posts'); $('editor-done').onclick = () => setView('posts'); $('duplicate-post').onclick = duplicatePost;
  $('download-markdown').onclick = () => { const post = postById(activePostId); if (post) exportMarkdown(post); };
  $('add-slide').onclick = () => { const post = postById(activePostId); post.slides.push({ headline: 'New slide headline', support: '', body: 'Write the thought you want to leave with your reader.', prompt: '', alt: 'Describe the main visual and summarize this slide.' }); activeSlide = post.slides.length - 1; save(); renderSlideEditor(); renderPreview(); };
  $('preview-prev').onclick = () => { const post = postById(activePostId); activeSlide = (activeSlide + post.slides.length - 1) % post.slides.length; renderSlideEditor(); renderPreview(); };
  $('preview-next').onclick = () => { const post = postById(activePostId); activeSlide = (activeSlide + 1) % post.slides.length; renderSlideEditor(); renderPreview(); };
  $('copy-current-slide').onclick = () => { const post = postById(activePostId); if (post) copyText(slideText(post.slides[activeSlide]), 'Slide copy'); };
  $('copy-post-caption').onclick = () => { const post = postById(activePostId); if (post) copyText(post.caption || '', 'Caption'); };
  $('copy-post-alt').onclick = () => { const post = postById(activePostId); if (post) copyText(post.slides.map((slide, index) => `Slide ${index + 1}: ${slide.alt}`).join('\n'), 'Alt descriptions'); };
  $('delete-post').onclick = () => { const post = postById(activePostId); if (!post || !confirm(`Archive “${post.title}”? It remains in your backup and can be restored from the Archived filter.`)) return; post.status = 'Archived'; save(); setView('posts'); announce('Moved to archive.'); };
  $('export-workspace').onclick = exportWorkspace; $('top-export').onclick = exportWorkspace;
  $('import-workspace').onclick = () => $('import-file').click();
  $('import-file').onchange = (event) => { if (event.target.files[0]) importWorkspace(event.target.files[0]); event.target.value = ''; };
  $('global-search').oninput = (event) => { searchTerm = event.target.value; if (activeView !== 'posts') setView('posts'); else renderPosts(); };
  document.addEventListener('keydown', (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); $('global-search').focus(); }
    if (event.key === 'Escape' && activeView === 'editor') setView('posts');
  });
  $('month-prev').onclick = () => { calendarDate = new Date(calendarDate.getFullYear(), calendarDate.getMonth() - 1, 1); renderCalendar(); };
  $('month-next').onclick = () => { calendarDate = new Date(calendarDate.getFullYear(), calendarDate.getMonth() + 1, 1); renderCalendar(); };
  $('calendar-today').onclick = () => { const now = new Date(); calendarDate = new Date(now.getFullYear(), now.getMonth(), 1); renderCalendar(); };
  document.querySelectorAll('.library-tab').forEach((button) => { button.onclick = () => { libraryTab = button.dataset.library; document.querySelectorAll('.library-tab').forEach((tab) => tab.classList.toggle('is-active', tab === button)); renderLibrary(); }; });
  $('library-refresh').onclick = () => { renderLibrary(); announce('Library refreshed.'); };
  $('create-post').onclick = (event) => { event.preventDefault(); $('new-post-form').requestSubmit(); };
  bindPostFields();
  renderOverview();
})();
