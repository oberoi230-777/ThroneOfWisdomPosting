(() => {
  const decks = window.DECKS;
  const $ = (id) => document.getElementById(id);
  let activeDeck = 0;
  let activeSlide = 0;
  const nav = $('deck-nav');
  const filmstrip = $('filmstrip');
  const esc = (s) => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
  const asset = (deck, slide, ext='png') => `../assets/carousels/${deck.slug}/slide-${String(slide+1).padStart(2,'0')}.${ext}`;

  function makeDeckNav() {
    nav.innerHTML = decks.map((d,i) => `<button class="deck-tab ${i===activeDeck?'is-active':''}" data-deck="${i}" aria-pressed="${i===activeDeck}"><span class="tab-number">0${i+1}</span><span class="tab-title">${esc(d.title)}</span><span class="tab-arrow">↗</span></button>`).join('');
    nav.querySelectorAll('[data-deck]').forEach(btn => btn.addEventListener('click', () => selectDeck(Number(btn.dataset.deck))));
  }
  function makeFilmstrip(deck) {
    filmstrip.innerHTML = deck.slides.map((s,i) => `<button class="film-thumb ${i===activeSlide?'is-active':''}" data-slide="${i}" aria-label="Go to slide ${i+1}: ${esc(s.heading)}" aria-current="${i===activeSlide?'true':'false'}"><img src="${asset(deck,i)}" alt="" loading="lazy"><span>0${i+1}</span></button>`).join('');
    filmstrip.querySelectorAll('[data-slide]').forEach(btn => btn.addEventListener('click', () => selectSlide(Number(btn.dataset.slide))));
  }
  function selectDeck(index) {
    activeDeck = (index + decks.length) % decks.length;
    activeSlide = 0;
    makeDeckNav();
    makeFilmstrip(decks[activeDeck]);
    render();
  }
  function selectSlide(index) {
    activeSlide = (index + 5) % 5;
    makeFilmstrip(decks[activeDeck]);
    render();
  }
  function render() {
    const d=decks[activeDeck], slide=d.slides[activeSlide];
    $('theme-label').textContent=d.topic;
    $('deck-title').textContent=d.title;
    $('post-date').textContent=d.date;
    $('visual-style').textContent=d.style;
    $('stage-count').textContent=`0${activeSlide+1} / 05`;
    $('hero-image').src=asset(d,activeSlide);
    $('hero-image').alt=slide.alt;
    $('slide-heading').textContent=slide.heading;
    $('slide-body').textContent=slide.body;
    $('audience-need').textContent=d.need;
    $('alt-description').textContent=slide.alt;
    $('audience-question').textContent=d.question;
    $('hashtags').innerHTML=d.hashtags.map(tag=>`<span>${esc(tag)}</span>`).join('');
    $('download-slide').href=asset(d,activeSlide);
    $('download-slide').download=`throne-of-wisdom-${d.id}-slide-${String(activeSlide+1).padStart(2,'0')}.png`;
    $('open-vector').href=asset(d,activeSlide,'svg');
    const animation=$('animation-card');
    if(d.animation) {
      const base=`../assets/carousels/animations/${d.animation.gif}`;
      animation.innerHTML=`<div class="animation-preview"><img src="${base}" alt="Animated visual for ${esc(d.title)}" loading="lazy"><div><span class="animation-kicker">MOTION STUDY</span><strong>${esc(d.animation.label)}</strong></div></div><a class="animation-download" href="../assets/carousels/animations/${d.animation.mp4}" download>Download MP4 <span>↓</span></a>`;
      animation.hidden=false;
    } else {
      animation.innerHTML='<div class="still-note"><span class="still-mark">✳</span><div><span class="animation-kicker">A STILL MOMENT</span><strong>Created to be read slowly.</strong></div><span class="still-label">NO LOOP</span></div>';
      animation.hidden=false;
    }
    document.title=`${d.title} — Carousel Studio`;
    $('toast').textContent='';
  }
  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
      $('toast').textContent=`${label} copied to clipboard`;
      window.setTimeout(()=>{ $('toast').textContent=''; },2200);
    } catch {
      $('toast').textContent='Clipboard permission unavailable — select and copy the text.';
    }
  }
  $('prev').addEventListener('click',()=>selectSlide(activeSlide-1));
  $('next').addEventListener('click',()=>selectSlide(activeSlide+1));
  $('copy-caption').addEventListener('click',()=>copyText(decks[activeDeck].caption,'Caption'));
  $('copy-alt').addEventListener('click',()=>copyText(decks[activeDeck].slides[activeSlide].alt,'Alt description'));
  document.addEventListener('keydown',e=>{
    if(e.altKey||e.ctrlKey||e.metaKey||['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) return;
    if(e.key==='ArrowRight') selectSlide(activeSlide+1);
    if(e.key==='ArrowLeft') selectSlide(activeSlide-1);
    if(e.key==='1'||e.key==='2'||e.key==='3') selectDeck(Number(e.key)-1);
  });
  makeDeckNav();
  makeFilmstrip(decks[activeDeck]);
  render();
})();
