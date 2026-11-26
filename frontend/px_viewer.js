// ============================================================================
// Exact Pixel Chennai (pixelchennai.com) OpenSeadragon Viewer + OASIS Bridge
// Uses the live tile pyramids from tiles.pixelchennai.com, viewer_x6.json,
// cover_x6.json, search_x6.json, and minimap_x6.webp, plus an SVG overlay
// that projects OASIS's 250 m analysis circle, clickable buildings, and rays
// via the exact polynomial transform (ll2px / px2ll).
// ============================================================================
(() => {
  const wrap = document.getElementById('px-wrap');
  if (!wrap || !window.OpenSeadragon) return;

  const $ = (s, el = wrap) => el.querySelector(s);
  const $$ = (s, el = wrap) => [...el.querySelectorAll(s)];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const store = {
    get: k => { try { return localStorage.getItem(k); } catch { return null; } },
    set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
  };

  const TA = {
    search: 'தேடல்', places: 'இடங்கள்', out: 'சிறிது', in: 'பெரிது', full: 'முழுத்திரை', layer: 'AI ஓவியம்', share: 'பகிர்', about: 'பற்றி', mode3d: '3D தரவு',
    labels: 'பெயர்கள்', tipLabels: 'இடங்கள், முக்கியச் சாலைகளின் பெயர்களை வரைபடத்தில் காட்டு (N)', kLabels: 'இடம், சாலைப் பெயர்களைக் காட்ட / மறைக்க',
    lang: 'மொழி', langTip: 'மொழி: தமிழ். ஆங்கிலத்துக்கு மாற', hideTools: 'கருவிகளை மறை', showTools: 'கருவிகளைக் காட்டு',
    tipSearch: 'தேடல் (/)', tipPlaces: 'இந்த வரைபடத்தின் இடங்கள் (P)', tipFull: 'முழுத்திரை (F)', tipAbout: 'இந்த வரைபடம் பற்றி', tipIn: 'பெரிதாக்கு', tipOut: 'சிறிதாக்கு',
    tipShare: 'இந்தக் காட்சியின் இணைப்பைப் பகிர்', tipAi: 'AI பிக்சல் ஓவியம் காட்டப்படுகிறது. அடிப்படை வரைபடத்துக்கு மாற (L)', tipPlain: 'அடிப்படை வரைபடம் காட்டப்படுகிறது. AI பிக்சல் ஓவியத்துக்கு மாற (L)',
    close: 'மூடு', earlier: 'முந்தைய இடங்கள்', later: 'அடுத்த இடங்கள்', placesNav: 'இந்த வரைபடத்தின் இடங்கள்',
    copied: 'இணைப்பு நகலெடுக்கப்பட்டது', copyFailed: 'நகலெடுக்க முடியவில்லை.',
    searchPh: 'இடம், தெரு, அட்ச-தீர்க்கம்', searchLabel: 'வரைபடத்தில் தேடு', goCoords: 'இந்த இடத்துக்குச் செல்', outside: 'இந்த வரைபடத்துக்கு வெளியே',
    covers: 'இது 12.59 முதல் 13.29° வ, 80.13 முதல் 80.37° கி வரை உள்ளடக்கும்', noMatch: 'பொருத்தம் இல்லை. ஓர் இடம், தெரு அல்லது 13.0500, 80.2824 போன்ற அட்ச தீர்க்க ரேகையை முயலவும்.',
    Neighbourhood: 'பகுதி', Village: 'கிராமம்', Town: 'நகரம்', Area: 'பகுதி', Street: 'தெரு',
    credit: '© <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> பங்களிப்பாளர்கள், Overture Maps · ஓவியம்: <a href="https://pixelchennai.com" target="_blank">Pixel Chennai</a>',
    aboutH: 'இந்த வரைபடம் பற்றி',
    aboutIntro: 'பெருநகர சென்னை முழுவதும் ஒரே பிக்சல் ஓவிய வரைபடமாக. வடக்கே எண்ணூர் துறைமுகம் முதல் தெற்கே மாமல்லபுரம் வரை சுமார் 60 கி.மீ. கடற்கரையை நெருங்கிப் பெரிதாக்கிப் பார்க்கலாம்.',
    builtBy: 'உருவாக்கியவர்:', madeH: 'எப்படி உருவானது',
    made1: 'ஒவ்வொரு கட்டடமும் சாலையும் ஏரியும் மரமும் திறந்த தரவிலிருந்து தொடங்குகிறது: OpenStreetMap, Overture கட்டட அடித்தடங்கள், Google Open Buildings உயரங்கள், மரங்களின் பரப்பைக் காட்டும் செயற்கைக்கோள் வரைபடம். ஒரு நிரல் அந்தத் தரவை எளிய ஐசோமெட்ரிக் வரைபடமாக வரைகிறது. ஒவ்வொரு காட்சியும் ஒரே ஐசோமெட்ரிக் வரைவு; வரைபடமும் AI ஓவியமும் ஒரே கேமராவைப் பகிர்வதால் இரண்டும் சரியாகப் பொருந்துகின்றன.',
    made2: 'ஓவியத்தை வரைவது உள்ளூரில் இயங்கும் பட மாதிரியான Qwen-Image-Edit-2511. அது ஒரு MacBook-இன் GPU-வில், வேகத்துக்கான 4-படி LoRA-வுடனும், அதே Mac-இல் பயிற்றுவித்த எங்கள் சொந்த பாணி LoRA-வுடனும் இயங்குகிறது. அந்தப் பாணி திறந்த தரவிலிருந்து, Google-இன் Nano Banana வரைந்த சில ஓடுகளைக் கொண்டு பயிற்றுவிக்கப்பட்டது; அதன் பிறகு எல்லாம் முழுக்க உள்ளூரிலேயே இயங்குகிறது.',
    made3: 'மாதிரி ஒவ்வொரு வரைவின் அமைப்பையும் அப்படியே வைத்திருக்கிறது. ஆனாலும் மொட்டைமாடிப் பொருட்கள், மக்கள், போக்குவரத்து, கடைப் பலகைகள் போன்ற சிறு விவரங்களைத் தானே கற்பனை செய்கிறது. அதனால் ஒவ்வொரு படமும் சரிபார்க்கப்பட்டு, AI ஓவியம் என்று குறிக்கப்படுகிறது. கடல், ஆறுகள், உப்பங்கழிகள் ஆகியவை வரையப்பட்ட ஒரே நீர்ப்பரப்பு; தரவைப் பின்பற்றி வரையப்பட்டவை அல்ல. அடியில் உள்ள எளிய வரைபடத்தைப் பார்க்க, கருவிகளில் <b>AI ஓவியம்</b> என்பதை அணைக்கவும்.',
    aroundH: 'பயன்படுத்தும் முறை', kDrag: 'இழு, உருட்டு அல்லது கிள்ளு', kMove: 'நகர்த்த, பெரிதாக்க', kSearch: 'இடங்கள், தெருக்கள் அல்லது அட்ச தீர்க்க ரேகையைத் தேட', kPlaces: 'இந்த வரைபடத்தின் இடங்கள்',
    kLayer: 'AI ஓவியத்தை இயக்க / அணைக்க', kFull: 'முழுத்திரை', kClose: 'மூட',
    creditsH: 'தரவும் நன்றியும்', cData: 'வரைபடத் தரவு ©', cContrib: 'பங்களிப்பாளர்கள் (ODbL)', cFoot: 'கட்டட அடித்தடங்கள்:', cHeights: 'கட்டட உயரங்கள்: Google Open Buildings 2.5D (CC BY 4.0)',
    cCanopy: 'மரங்களின் பரப்பு: Meta, World Resources Institute (CC BY 4.0); கடற்கரைகள்: ESA WorldCover (CC BY 4.0)', cType: 'எழுத்துருக்கள்: Baloo Thambi 2, Mukta Malar, Hind Madurai, Silkscreen (SIL Open Font License)', cViewer: 'காட்சிக் கருவி:',
  };
  const EN = {
    search: 'Search', places: 'Places', out: 'Out', in: 'In', full: 'Full', layer: 'AI art', share: 'Share', about: 'About', mode3d: '3D Data',
    labels: 'Labels', tipLabels: 'Names of places and main roads on the map (N)', kLabels: 'Place and road names on or off',
    lang: 'Language', langTip: 'Language: English. Switch to Tamil', hideTools: 'Hide tools', showTools: 'Show tools',
    tipSearch: 'Search (/)', tipPlaces: 'Places on this map (P)', tipFull: 'Full screen (F)', tipAbout: 'About this map', tipIn: 'Zoom in', tipOut: 'Zoom out',
    tipShare: 'Share a link to this view', tipAi: 'Showing the AI pixel art. Switch to the procedural drawing (L)', tipPlain: 'Showing the procedural drawing. Switch to the AI pixel art (L)',
    close: 'Close', earlier: 'Earlier places', later: 'Later places', placesNav: 'Places on this map',
    copied: 'Link copied', copyFailed: 'Copy failed.',
    searchPh: 'A place, a street or lat, long', searchLabel: 'Search the map', goCoords: 'Go to these coordinates', outside: 'Outside this map',
    covers: 'It covers 12.59 to 13.29° N, 80.13 to 80.37° E', noMatch: 'No matches. Try a place, a street, or coordinates like 13.0500, 80.2824.',
    Neighbourhood: 'Neighbourhood', Village: 'Village', Town: 'Town', Area: 'Area', Street: 'Street',
    credit: '© <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> contributors, Overture Maps · illustration: <a href="https://pixelchennai.com" target="_blank">Pixel Chennai</a>',
    aboutH: 'About this map',
    aboutIntro: 'Greater Chennai as one pixel-art map you can zoom right into, about 60 km of coast from Ennore Port in the north to Mahabalipuram in the south.',
    builtBy: 'Built by', madeH: "How it's made",
    made1: 'Every building, road, lake and tree starts from open data: OpenStreetMap and Overture building footprints, Google Open Buildings heights and a satellite map of tree canopy. A program draws that data as a plain isometric map. Every view is one isometric render, with the map and an AI illustration sharing a single camera so they line up.',
    made2: "The illustration comes from a local image model, Qwen-Image-Edit-2511, run on a MacBook's GPU with a 4-step LoRA for speed and our own style LoRA trained on that Mac. The style was trained from open data, using Google's Nano Banana for a few tiles; after that it runs completely locally.",
    made3: 'The model keeps the layout of each render, though it still invents small details such as rooftop clutter, people, traffic and shop signs, so every picture is checked and labelled as an AI illustration. The sea, rivers and backwaters are one painted water texture, not traced. Switch off <b>AI art</b> in the tools to see the plain drawing underneath.',
    aroundH: 'Getting around', kDrag: 'Drag, scroll or pinch', kMove: 'Move and zoom', kSearch: 'Search places, streets or lat, long', kPlaces: 'Places on this map', kLayer: 'AI art on or off', kFull: 'Full screen', kClose: 'Close',
    creditsH: 'Data and credits', cData: 'Map data ©', cContrib: 'contributors (ODbL)', cFoot: 'Building footprints:', cHeights: 'Building heights: Google Open Buildings 2.5D (CC BY 4.0)',
    cCanopy: 'Tree canopy: Meta and World Resources Institute (CC BY 4.0); beaches: ESA WorldCover (CC BY 4.0)', cType: 'Type: Baloo Thambi 2, Mukta Malar, Hind Madurai and Silkscreen (SIL Open Font License)', cViewer: 'Viewer:',
  };

  let ta = (store.get('ic-lang') || 'en') === 'ta';
  const t = k => (ta && TA[k]) || EN[k] || k;
  const pname = p => ta ? p.ta : p.name;
  const pother = p => ta ? p.name : p.ta;

  const ICONS = {
    labels: '<path d="M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4z"/><path d="M7.5 7.5h.01"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    places: '<path d="M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01"/>',
    out: '<path d="M5 12h14"/>',
    in: '<path d="M5 12h14M12 5v14"/>',
    full: '<path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/>',
    layer: '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m2 12.65 9.17 4.16a2 2 0 0 0 1.66 0L22 12.65M2 17.65l9.17 4.16a2 2 0 0 0 1.66 0L22 17.65"/>',
    mode3d: '<path d="M12 3 2 8l10 5 10-5-10-5Z"/><path d="v10M2 8v8l10 5 10-5V8"/>',
    share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>',
    about: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    chev: '<path d="m9 18 6-6-6-6"/>',
    left: '<path d="m15 18-6-6 6-6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    road: '<path d="M5 21 9 3M19 21 15 3M12 6v2M12 11v2M12 16v2"/>',
    poi: '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    target: '<circle cx="12" cy="12" r="8"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>',
    area: '<path d="M14.1 6.3 9.9 4.2a2 2 0 0 0-1.8 0L3.6 6.5a1 1 0 0 0-.6.9v12.2a1 1 0 0 0 1.4.9l3.7-1.9a2 2 0 0 1 1.8 0l4.2 2.1a2 2 0 0 0 1.8 0l4.5-2.3a1 1 0 0 0 .6-.9V5.4a1 1 0 0 0-1.4-.9l-3.7 1.9a2 2 0 0 1-1.8 0Z"/><path d="M15 6.6v14M9 3.4v14"/>',
  };
  const icon = n => `<svg class="i" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;

  const CFG = {
    data: '/px/viewer_x6.json',
    search: '/px/search_x6.json',
    cover: '/px/cover_x6.json',
    base: '{"u":"https://tiles.pixelchennai.com/tiles/chennai_x6b_files/","w":310851,"h":219672}',
    ai: '{"u":"https://tiles.pixelchennai.com/tiles/chennai_ai_x6_files/","w":621702,"h":439344}',
    patches: '[[500736,357888,502784,359936,2]]',
    tv: '2',
    bg: '#201e1c',
  };

  const layerSrc = s => {
    try {
      const o = JSON.parse(s);
      return {
        Image: {
          xmlns: 'http://schemas.microsoft.com/deepzoom/2008',
          Url: o.u,
          Format: 'webp',
          Overlap: '0',
          TileSize: '512',
          Size: { Width: String(o.w), Height: String(o.h) },
        },
      };
    } catch { return s; }
  };

  OpenSeadragon.setImageFormatsSupported({ webp: true });
  if (CFG.tv) {
    const origGetTileUrl = OpenSeadragon.DziTileSource.prototype.getTileUrl;
    let patches = [];
    try { patches = JSON.parse(CFG.patches || '[]'); } catch {}
    OpenSeadragon.DziTileSource.prototype.getTileUrl = function (level, x, y) {
      let ver = CFG.tv;
      if (patches.length && this.tilesUrl.includes('_ai_')) {
        const side = this.getTileWidth(level) * 2 ** (this.maxLevel - level), x0 = x * side, y0 = y * side;
        let n = 0;
        for (const p of patches) if (p[0] < x0 + side && p[2] > x0 && p[1] < y0 + side && p[3] > y0) n = Math.max(n, p[4]);
        if (n) ver += '-' + n;
      }
      return origGetTileUrl.call(this, level, x, y) + '?v=' + ver;
    };
  }

  const v = window.pxViewer = OpenSeadragon({
    id: 'px-map',
    prefixUrl: 'https://cdnjs.cloudflare.com/ajax/libs/openseadragon/4.1.0/images/',
    tileSources: layerSrc(CFG.base),
    showNavigationControl: false,
    showNavigator: false,
    imageSmoothingEnabled: false,
    maxZoomPixelRatio: 6,
    minZoomImageRatio: 0.6,
    visibilityRatio: 0.5,
    animationTime: 0.9,
    springStiffness: 7,
    gestureSettingsMouse: { clickToZoom: false },
    gestureSettingsTouch: { pinchRotate: false },
    backgroundColor: CFG.bg,
  });

  const base = () => v.world.getItemAt(0);
  const aiItem = () => v.world.getItemCount() > 1 ? v.world.getItemAt(1) : null;
  let D = null, current = null, dockMode = null, aiOn = true, opened = false;
  const dock = $('.dock'), strip = $('.strip'), input = $('#px-q'), results = $('#px-results'), nav = $('.tools');
  const mobile = () => wrap.clientWidth <= 720;
  const byN = n => D?.places.find(p => p.n === n);

  const poly = (c, t) => c.reduce((s, k, i) => s + k * t[i], 0);
  const ll2px = (lon, lat) => {
    const g = D.geo, u = lon - g.c0[0], w = lat - g.c0[1], t = [1, u, w, u * u, u * w, w * w];
    return [poly(g.fx, t), poly(g.fy, t)];
  };
  const px2ll = (x, y) => {
    const g = D.geo, u = (x - g.p0[0]) / 1e5, w = (y - g.p0[1]) / 1e5, t = [1, u, w, u * u, u * w, w * w];
    return [poly(g.glo, t), poly(g.gla, t)];
  };

  function centre() {
    const it = base();
    if (!it) return [155925, 112822, 0.5];
    const c = it.viewportToImageCoordinates(v.viewport.getCenter(true));
    return [c.x, c.y, it.viewportToImageZoom(v.viewport.getZoom(true))];
  }
  const fit = z => mobile() ? z * 2 / 3 : z;

  let flight = 0;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const stopFly = () => { cancelAnimationFrame(flight); flight = 0; };

  function glide(c1, w1) {
    const c0 = v.viewport.getCenter(true), w0 = 1 / v.viewport.getZoom(true), R = 1.42, R2 = R * R;
    const dx = c1.x - c0.x, dy = c1.y - c0.y, d = Math.hypot(dx, dy);
    let S, at;
    if (d * R2 < 1e-6 * w0) {
      S = Math.log(w1 / w0) / R;
      at = t => [t, w0 * Math.exp(R * t * S)];
    } else {
      const r = (w, k) => {
        const b = (w1 * w1 - w0 * w0 + k * R2 * R2 * d * d) / (2 * w * R2 * d);
        return Math.log(Math.sqrt(b * b + 1) - b);
      };
      const r0 = r(w0, 1), r1 = r(w1, -1), ch = Math.cosh(r0), sh = Math.sinh(r0);
      S = (r1 - r0) / R;
      at = t => {
        const q = R * t * S + r0;
        return [w0 / (R2 * d) * (ch * Math.tanh(q) - sh), w0 * ch / Math.cosh(q)];
      };
    }
    const ms = Math.max(900, Math.min(3400, Math.abs(S) * 780)), t0 = performance.now();
    const ease = t => 0.5 - Math.cos(Math.PI * t) / 2;
    const step = now => {
      const t = Math.min(1, (now - t0) / ms), [u, w] = t < 1 ? at(ease(t)) : [1, w1];
      v.viewport.zoomTo(1 / w, null, true);
      v.viewport.panTo(new OpenSeadragon.Point(c0.x + u * dx, c0.y + u * dy), true);
      flight = t < 1 ? requestAnimationFrame(step) : 0;
    };
    flight = requestAnimationFrame(step);
  }

  function flyTo(x, y, z, instant) {
    const it = base();
    if (!it || v.container.clientWidth < 50) return;      // hidden behind the landing page: no size yet
    // The viewer can still hold the size it had while hidden; a zoom worked out from that is far off
    const size = OpenSeadragon.getElementSize(v.container);
    if (Math.abs(v.viewport.getContainerSize().x - size.x) > 1) v.viewport.resize(size, false);
    const Z = it.imageToViewportZoom(z), W = v.container.clientWidth || 800, pt = it.imageToViewportCoordinates(x, y);
    const dw = !mobile() && !dock.hidden ? 320 : 0;
    const sh = mobile() && !dock.hidden ? dock.offsetHeight : !strip.hidden ? strip.offsetHeight + 16 : 0;
    const c = new OpenSeadragon.Point(pt.x - dw / 2 / (Z * W), pt.y + sh / 2 / (Z * W));
    stopFly();
    if (!instant && !calm.matches) return glide(c, 1 / Z);
    v.viewport.zoomTo(Z, null, instant);
    v.viewport.panTo(c, instant);
  }

  for (const ev of ['canvas-press', 'canvas-scroll', 'canvas-pinch', 'canvas-key']) v.addHandler(ev, stopFly);

  let smoothing = null;
  function smooth() {
    const it = aiOn && aiItem() ? aiItem() : base();
    if (!it || !v.drawer) return;
    const want = it.viewportToImageZoom(v.viewport.getZoom(true)) * devicePixelRatio < 0.99;
    if (want !== smoothing) { smoothing = want; v.drawer.setImageSmoothingEnabled(want); }
  }
  v.addHandler('zoom', smooth);

  const PRI = { study: 0, heritage: 0, coast: 1, landmarks: 1, areas: 2 };
  let declT = 0;

  let labelsOn = store.get('ic-labels') !== 'off';
  const roadLayer = document.createElement('div');
  roadLayer.className = 'roads';
  $('#px-map').appendChild(roadLayer);
  const roadEls = new Map(), TIER_ZOOM = [0.045, 0.11, 0.26];

  function drawRoads(kept) {
    const show = new Map();
    if (labelsOn && D && D.roads && opened) {
      const z = centre()[2], it = base(), W = wrap.clientWidth, H = wrap.clientHeight;
      D.roads.forEach((r, i) => {
        if (z < TIER_ZOOM[r[6]]) return;
        const p = v.viewport.pixelFromPoint(it.imageToViewportCoordinates(r[2], r[3]), true);
        if (p.x < -60 || p.x > W + 60 || p.y < -30 || p.y > H + 30) return;
        const text = ta ? r[1] : r[0], w = text.length * (ta ? 7.4 : 8.2) + 16, h = 20;
        const c = Math.abs(Math.cos(r[4] * Math.PI / 180)), sn = Math.abs(Math.sin(r[4] * Math.PI / 180));
        const bw = (w * c + h * sn) / 2 + 8, bh = (w * sn + h * c) / 2 + 6, box = [p.x - bw, p.y - bh, p.x + bw, p.y + bh];
        if (kept.some(k => box[0] < k[2] && box[2] > k[0] && box[1] < k[3] && box[3] > k[1])) return;
        kept.push(box);
        show.set(i, [p, r, text]);
      });
    }
    for (const [i, el] of roadEls) if (!show.has(i)) { el.remove(); roadEls.delete(i); }
    for (const [i, [p, r, text]] of show) {
      let el = roadEls.get(i);
      if (!el) {
        el = document.createElement('span');
        el.className = 'road';
        roadLayer.appendChild(el);
        roadEls.set(i, el);
      }
      if (ta) el.setAttribute('lang', 'ta'); else el.removeAttribute('lang');
      el.textContent = text;
      el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -50%) rotate(${r[4]}deg)`;
    }
  }

  function declutter() {
    if (!D || !D.places[0]?.pin) return;
    const kept = [], order = [...D.places].sort((a, b) => (b === current) - (a === current) || (PRI[a.cat] ?? 1) - (PRI[b.cat] ?? 1) || a.n - b.n);
    for (const p of order) {
      const r = p.pin.getBoundingClientRect(), box = [r.left - 4, r.top - 4, r.right + 4, r.bottom + 4];
      const hit = p !== current && kept.some(k => box[0] < k[2] && box[2] > k[0] && box[1] < k[3] && box[3] > k[1]);
      p.pin.classList.toggle('hide', hit);
      if (!hit) kept.push(box);
    }
    drawRoads(kept);
    drawOasisOverlay();
  }

  function setLabels(on) {
    labelsOn = on;
    store.set('ic-labels', on ? 'on' : 'off');
    wrap.classList.toggle('labels', on);
    tool('labels')?.setAttribute('aria-pressed', on);
    declutter();
  }

  v.addHandler('update-viewport', () => {
    cancelAnimationFrame(declT);
    declT = requestAnimationFrame(declutter);
  });

  function setAiLayer(on) {
    aiOn = on;
    const it = aiItem();
    if (it) it.setOpacity(on ? 1 : 0);
    smooth();
    const b = tool('layer');
    if (b) {
      b.setAttribute('aria-pressed', on);
      b.title = t(on ? 'tipAi' : 'tipPlain');
    }
    underlay();
  }

  let cover = null, coverOff = !CFG.cover, aiComing = false;
  function underlay() {
    const b = base(), ai = aiItem();
    if (!b) return;
    let solidAi = false;
    if (!coverOff && aiOn && (ai || aiComing)) {
      if (!cover) return;
      const r = v.viewport.getBounds(true), k = cover.k;
      const x0 = Math.floor(r.x * k), y0 = Math.floor(r.y * k), x1 = Math.ceil((r.x + r.width) * k), y1 = Math.ceil((r.y + r.height) * k);
      solidAi = x0 >= 0 && y0 >= 0 && x1 <= cover.w && y1 <= cover.h && cover.sum(x0, y0, x1, y1) === (x1 - x0) * (y1 - y0);
    }
    const z = centre()[2];
    // Prevent mixed half-AI / half-plain buildings at the boundary of cover_x6.json when zoomed in
    if (aiOn && ai) {
      const showAi = solidAi || z < 0.22;
      if (ai.getOpacity() !== (showAi ? 1 : 0)) ai.setOpacity(showAi ? 1 : 0);
    }
    if (b.getOpacity() !== (solidAi ? 0 : 1)) b.setOpacity(solidAi ? 0 : 1);
  }
  const drawingBack = () => { if (!coverOff) { coverOff = true; underlay(); } };

  if (CFG.cover) {
    fetch(CFG.cover).then(r => r.json()).then(d => {
      const w = d.w, h = d.h, S = new Uint32Array((w + 1) * (h + 1));
      for (let y = 0; y < h; y++) {
        const on = new Uint8Array(w), row = d.rows[y];
        for (let i = 0; i < row.length; i += 2) on.fill(1, row[i], row[i + 1]);
        for (let x = 0, n = 0; x < w; x++) { n += on[x]; S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + n; }
      }
      cover = { w, h, k: d.aw / d.px, sum: (x0, y0, x1, y1) => S[y1 * (w + 1) + x1] - S[y0 * (w + 1) + x1] - S[y1 * (w + 1) + x0] + S[y0 * (w + 1) + x0] };
      underlay();
    }).catch(drawingBack);
    setTimeout(() => { if (!cover) drawingBack(); }, 5000);
    v.addHandler('update-viewport', underlay);
    v.addHandler('tile-load-failed', e => {
      if (!cover || coverOff || !e.tile || e.tiledImage !== aiItem()) return;
      const q = e.tile.bounds, k = cover.k, x0 = Math.max(0, Math.floor(q.x * k)), y0 = Math.max(0, Math.floor(q.y * k));
      const x1 = Math.min(cover.w, Math.ceil((q.x + q.width) * k)), y1 = Math.min(cover.h, Math.ceil((q.y + q.height) * k));
      if (x1 > x0 && y1 > y0 && cover.sum(x0, y0, x1, y1) > 0) drawingBack();
    });
  }

  v.addOnceHandler('open', () => {
    opened = true;
    if (!coverOff && aiOn) { aiComing = true; base().setOpacity(0); }
    const ai = layerSrc(CFG.ai);
    v.addTiledImage({
      tileSource: ai,
      x: 0,
      width: 1,
      success: () => setAiLayer(aiOn),
      error: () => { aiComing = false; drawingBack(); },
    });
    ready();
  });

  // Build tools bar
  function buildTools() {
    const TOOLS = [
      ['search', t('search')], ['places', t('places')], 0,
      ['out', t('out')], ['in', t('in')], ['full', t('full')], 0,
      ['layer', t('layer')], ['labels', t('labels')], ['mode3d', t('mode3d')], ['about', t('about')], ['lang', t('lang')], 0,
      ['collapse', ''],
    ];
    nav.innerHTML = TOOLS.map(item => !item ? '<i class="sep" aria-hidden="true"></i>' :
      `<button class="tool${item[0] === 'search' ? ' tool-search' : ''}" type="button" data-tool="${item[0]}"
        aria-label="${item[1] || EN.hideTools}">${item[0] === 'lang'
          ? `<span class="sw" aria-hidden="true"><b${ta ? '' : ' class="on"'}>EN</b><b lang="ta"${ta ? ' class="on"' : ''}>த</b></span>`
          : icon(item[0] === 'collapse' ? 'chev' : item[0])}${item[1] ? `<span class="lbl">${item[1]}</span>` : ''}</button>`
    ).join('');
    tool('search').title = t('tipSearch');
    tool('places').title = t('tipPlaces');
    tool('full').title = t('tipFull');
    tool('about').title = t('tipAbout');
    tool('in').title = t('tipIn');
    tool('out').title = t('tipOut');
    tool('labels').title = t('tipLabels');
    tool('labels').setAttribute('aria-pressed', labelsOn);
    tool('layer').setAttribute('aria-pressed', aiOn);
    tool('layer').title = t(aiOn ? 'tipAi' : 'tipPlain');
    tool('lang').title = t('langTip');
    input.placeholder = t('searchPh');
    $('.credit').innerHTML = t('credit');
    syncTools();
  }
  const tool = n => nav.querySelector(`[data-tool="${n}"]`);
  buildTools();

  nav.addEventListener('click', e => {
    const b = e.target.closest('[data-tool]');
    if (!b) return;
    const tk = b.dataset.tool;
    if (['in', 'out'].includes(tk)) stopFly();
    if (tk === 'search') openSearch();
    if (tk === 'places') strip.hidden ? showPlaces() : closePlaces();
    if (tk === 'in' || tk === 'out') { v.viewport.zoomBy(tk === 'in' ? 1.6 : 1 / 1.6); v.viewport.applyConstraints(); }
    if (tk === 'full') document.fullscreenElement ? document.exitFullscreen() : wrap.requestFullscreen?.().catch(() => {});
    if (tk === 'layer') setAiLayer(!aiOn);
    if (tk === 'labels') setLabels(!labelsOn);
    if (tk === 'mode3d') toggle3dMode(true);
    if (tk === 'about') dockMode === 'about' ? closeDock() : showAbout();
    if (tk === 'collapse') {
      const c = nav.classList.toggle('collapsed');
      store.set('ic-tools', c ? 'collapsed' : '');
    }
    if (tk === 'lang') {
      ta = !ta;
      store.set('ic-lang', ta ? 'ta' : 'en');
      buildTools();
      refreshPinLabels();
      if (!strip.hidden) { strip.innerHTML = ''; showPlaces(); }
      if (dockMode === 'about') showAbout();
      declutter();
    }
  });

  function toggle3dMode(show3d) {
    wrap.hidden = show3d;
    window.mapViewChanged?.(!show3d);        // the view buttons in urban.js follow
    if (!show3d && D) {
      syncAreaFromOasis(true);
    } else if (window.uMap) {
      window.uMap.resize();
    }
  }

  function syncTools() {
    tool('places')?.setAttribute('aria-pressed', !strip.hidden);
    tool('about')?.setAttribute('aria-pressed', dockMode === 'about');
  }

  // Minimap locator
  function miniMap() {
    const M = D.mini, box = $('.mini');
    if (!M || !box) return;
    const [a, b, c, d, e, f] = M.A, det = a * e - b * d, img = $('img', box), polyEl = $('polygon', box), dot = $('circle', box);
    img.src = '/px/' + M.img;
    $('svg', box).setAttribute('viewBox', `0 0 ${M.w} ${M.h}`);
    box.hidden = false;
    const toMini = (x, y) => {
      const E = (e * (x - c) - b * (y - f)) / det, N = (a * (y - f) - d * (x - c)) / det;
      return [(E - M.e[0]) / (M.e[1] - M.e[0]) * M.w, (M.n[1] - N) / (M.n[1] - M.n[0]) * M.h];
    };
    const toPx = (u, w) => {
      const E = M.e[0] + u * (M.e[1] - M.e[0]), N = M.n[1] - w * (M.n[1] - M.n[0]);
      return [a * E + b * N + c, d * E + e * N + f];
    };
    let mt = 0;
    const draw = () => {
      const r = v.viewport.getBounds(true), it = base();
      if (!it) return;
      const pts = [[r.x, r.y], [r.x + r.width, r.y], [r.x + r.width, r.y + r.height], [r.x, r.y + r.height]]
        .map(([x, y]) => { const q = it.viewportToImageCoordinates(x, y); return toMini(q.x, q.y); });
      polyEl.setAttribute('points', pts.map(q => q.map(n => n.toFixed(1)).join(',')).join(' '));
      const span = Math.max(...pts.map(q => Math.hypot(q[0] - pts[0][0], q[1] - pts[0][1])));
      dot.setAttribute('cx', (pts.reduce((s, q) => s + q[0], 0) / 4).toFixed(1));
      dot.setAttribute('cy', (pts.reduce((s, q) => s + q[1], 0) / 4).toFixed(1));
      dot.style.visibility = span < 28 ? 'visible' : 'hidden';
    };
    v.addHandler('update-viewport', () => { cancelAnimationFrame(mt); mt = requestAnimationFrame(draw); });
    draw();
    let drag = null;
    const at = ev => {
      const r = img.getBoundingClientRect();
      return toPx((ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height);
    };
    box.addEventListener('pointerdown', ev => { drag = { x: ev.clientX, y: ev.clientY, moved: false }; box.setPointerCapture(ev.pointerId); ev.preventDefault(); });
    box.addEventListener('pointermove', ev => {
      if (!drag || (!drag.moved && Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) < 4)) return;
      drag.moved = true; box.classList.add('dragging');
      const [x, y] = at(ev); flyTo(x, y, centre()[2], true);
    });
    box.addEventListener('pointerup', ev => {
      if (drag && !drag.moved) { const [x, y] = at(ev); flyTo(x, y, centre()[2]); }
      drag = null; box.classList.remove('dragging');
    });
  }

  function refreshPinLabels() {
    if (!D) return;
    for (const p of D.places) {
      if (!p.pin) continue;
      p.pin.title = pname(p);
      const em = p.pin.querySelector('.nm');
      if (em) {
        if (ta) em.setAttribute('lang', 'ta'); else em.removeAttribute('lang');
        em.textContent = pname(p);
      }
    }
  }

  function ready() {
    if (!D || !opened) return;
    // Also inject the 3 key OASIS TNUHDB tenement study sites as pins if not already present
    const extraSites = [
      { name: "Kannagi Nagar TNUHDB", ta: "கண்ணகி நகர்", area: "Thoraipakkam", cat: "study", lat: 12.9312, lon: 80.2328, slug: "kannagi-nagar", img: "places_x6/sholinganallur.webp" },
      { name: "Perumbakkam TNUHDB", ta: "பெரும்பாக்கம்", area: "Perumbakkam", cat: "study", lat: 12.8972, lon: 80.2035, slug: "perumbakkam", img: "places_x6/sholinganallur.webp" },
      { name: "KP Park Pulianthope", ta: "புளியந்தோப்பு", area: "Pulianthope", cat: "study", lat: 13.0992, lon: 80.2647, slug: "kp-park", img: "places_x6/chennai-central.webp" },
    ];
    extraSites.forEach((s, idx) => {
      const [x, y] = ll2px(s.lon, s.lat);
      D.places.push({ ...s, x, y, n: 33 + idx, k: `${norm(s.name)} ${norm(s.ta)} ${norm(s.area)}` });
    });

    for (const p of D.places) {
      const el = document.createElement('div');
      el.className = 'pin' + (p.cat === 'study' ? ' study-pin' : '');
      el.title = pname(p);
      el.innerHTML = `<span class="b"><span>${p.n}</span><em class="nm"${ta ? ' lang="ta"' : ''}>${esc(pname(p))}</em></span><i></i>`;
      v.addOverlay({ element: el, location: base().imageToViewportCoordinates(p.x, p.y), placement: OpenSeadragon.Placement.BOTTOM });
      new OpenSeadragon.MouseTracker({
        element: el,
        clickHandler: () => {
          openPlace(p);
          setOasisCoords(p.lat, p.lon, p.name);
        },
      });
      p.pin = el;
    }
    setLabels(labelsOn);
    miniMap();
    syncAreaFromOasis(true);
  }

  fetch(CFG.data).then(r => r.json()).then(d => {
    D = d;
    D.places.forEach(p => { p.k = `${norm(p.name)} ${norm(p.ta)} ${norm(p.area)}`; });
    ready();
  });

  function setCurrent(p) {
    if (current && current.pin) current.pin.classList.remove('on');
    current = p;
    if (p && p.pin) p.pin.classList.add('on');
    $$('.pc', strip).forEach(c => c.setAttribute('aria-current', p && +c.dataset.n === p.n ? 'true' : 'false'));
  }

  function showDock(mode, html) {
    dockMode = mode;
    dock.innerHTML = html;
    dock.hidden = false;
    syncTools();
  }
  function closeDock() {
    dock.hidden = true;
    dockMode = null;
    syncTools();
  }

  function showPlaces() {
    if (!D) return;
    if (!dock.hidden) closeDock();
    if (!strip.firstChild) {
      strip.innerHTML = `<button class="strip-go" type="button" data-dir="-1" aria-label="${t('earlier')}">${icon('left')}</button>
        <ol class="strip-row">${D.places.map(p => `<li><button class="pc" type="button" data-n="${p.n}">
          <img src="https://pixelchennai.com/${p.img}" alt="" width="160" height="100" loading="lazy" draggable="false">
          <span class="pc-t"><span class="num">${p.n}</span><b${ta ? ' lang="ta"' : ''}>${esc(pname(p))}</b><span lang="${ta ? 'en' : 'ta'}">${esc(pother(p))}</span></span></button></li>`).join('')}</ol>
        <button class="strip-go" type="button" data-dir="1" aria-label="${t('later')}">${icon('chev')}</button>`;
    }
    strip.hidden = false;
    wrap.classList.add('strip-open');
    setCurrent(current);
    syncTools();
  }

  function closePlaces() {
    strip.hidden = true;
    wrap.classList.remove('strip-open');
    setCurrent(null);
    syncTools();
  }

  function openPlace(p, instant, z = 0.85) {
    if (!p) return;
    clearSpot();
    showPlaces();
    setCurrent(p);
    const card = $(`.pc[data-n="${p.n}"]`, strip), row = $('.strip-row', strip);
    if (card && row) row.scrollTo({ left: card.offsetLeft - (row.clientWidth - card.offsetWidth) / 2, behavior: instant ? 'auto' : 'smooth' });
    flyTo(p.x, p.y, fit(z), instant);
  }

  strip.addEventListener('click', e => {
    const go = e.target.closest('.strip-go'), row = $('.strip-row', strip);
    if (go && row) return row.scrollBy({ left: +go.dataset.dir * row.clientWidth * 0.8, behavior: 'smooth' });
    const c = e.target.closest('.pc');
    if (c) {
      const p = byN(+c.dataset.n);
      if (p) {
        openPlace(p);
        setOasisCoords(p.lat, p.lon, p.name);
      }
    }
  });
  strip.addEventListener('wheel', e => {
    if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
    const row = $('.strip-row', strip);
    if (row) { row.scrollLeft += e.deltaY; e.preventDefault(); }
  }, { passive: false });

  function showAbout() {
    if (!strip.hidden) closePlaces();
    showDock('about', `<div class="dock-h"><h2${ta ? ' lang="ta"' : ''}>OASIS 2.0 · ${t('aboutH')}<span lang="${ta ? 'en' : 'ta'}">${ta ? EN.aboutH : TA.aboutH}</span></h2><button class="icon-btn" type="button" data-act="close" aria-label="${t('close')}">${icon('x')}</button></div>
      <div class="dock-body about">
      <p><b>OASIS 2.0</b> — ${t('aboutIntro')}</p>
      <h3>${t('madeH')}</h3>
      <p>${t('made1')}</p>
      <p>${t('made2')}</p>
      <p>${t('made3')}</p>
      <h3>${t('aroundH')}</h3>
      <div class="keys"><span>${t('kDrag')}</span><span>${t('kMove')}</span><span><kbd>/</kbd></span><span>${t('kSearch')}</span>
        <span><kbd>P</kbd></span><span>${t('kPlaces')}</span><span><kbd>L</kbd></span><span>${t('kLayer')}</span><span><kbd>N</kbd></span><span>${t('kLabels')}</span><span><kbd>F</kbd></span><span>${t('kFull')}</span><span><kbd>Esc</kbd></span><span>${t('kClose')}</span></div>
      <h3>${t('creditsH')}</h3>
      <ul><li>${t('cData')} <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> ${t('cContrib')}</li>
        <li>${t('cFoot')} <a href="https://overturemaps.org" target="_blank">Overture Maps Foundation</a></li>
        <li>${t('cHeights')}</li>
        <li>${t('cCanopy')}</li>
        <li>${t('cType')}</li>
        <li>${t('cViewer')} <a href="https://openseadragon.github.io" target="_blank">OpenSeadragon</a></li></ul></div>`);
  }
  dock.addEventListener('click', e => { if (e.target.closest('[data-act="close"]')) closeDock(); });

  // Search
  function norm(s) { return String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim(); }
  const score = (k, q) => k.startsWith(q) ? 0 : (' ' + k).includes(' ' + q) ? 1 : k.includes(q) ? 2 : -1;
  const what = s => { s = String(s).replace(/^an? /, ''); return s.charAt(0).toUpperCase() + s.slice(1); };
  let index = null, hits = [], sel = -1, searchT = 0, spot = null;
  const loadIndex = () => index || (index = fetch(CFG.search).then(r => r.json()).then(d => {
    d.areas.forEach(a => { a.k = `${norm(a[0])} ${norm(a[1])}`; });
    d.streets.forEach(s => { s.k = `${norm(s[0])} ${norm(s[1])}`; });
    d.pois.forEach(p => { p.k = norm(p[0]); });
    return d;
  }));
  const KIND = { suburb: 'Neighbourhood', neighbourhood: 'Neighbourhood', quarter: 'Neighbourhood', village: 'Village', hamlet: 'Village', town: 'Town' };
  const uniq = (list, key) => { const s = new Set(); return list.filter(e => { const k = key(e); return !s.has(k) && s.add(k); }); };
  const take = (list, q, n) => list.map(e => [score(e.k, q), e]).filter(a => a[0] >= 0).sort((a, b) => a[0] - b[0]).slice(0, n).map(a => a[1]);

  async function runSearch() {
    const raw = input.value.trim(), q = norm(raw);
    sel = -1;
    if (!q || !D) { hits = []; results.hidden = true; return; }
    const out = [], ll = raw.match(/^(-?\d{1,3}(?:\.\d+)?)\s*[,\s]\s*(-?\d{1,3}(?:\.\d+)?)$/);
    if (ll) {
      let lat = +ll[1], lon = +ll[2];
      if (lat > 60 && lon < 60) [lat, lon] = [lon, lat];
      const b = D.geo.bbox;
      if (lon >= b[0] - 0.02 && lon <= b[2] + 0.02 && lat >= b[1] - 0.02 && lat >= b[3] + 0.02) {
        const [x, y] = ll2px(lon, lat);
        out.push({ kind: 'coord', title: `${lat.toFixed(5)}, ${lon.toFixed(5)}`, sub: t('goCoords'), x, y, lat, lon, z: 1 });
      } else out.push({ kind: 'none', title: t('outside'), sub: t('covers') });
    }
    take(D.places, q, 4).forEach(p => out.push({ kind: 'place', p, title: pname(p), sub: `${pother(p)} · ${p.area}` }));
    hits = out.slice();
    renderSearch();
    const ix = await loadIndex();
    if (norm(input.value.trim()) !== q) return;
    take(ix.areas, q, 3).forEach(a => out.push({ kind: 'area', title: a[0], sub: [a[1], t(KIND[a[2]] || 'Area')].filter(Boolean).join(' · '), x: a[3], y: a[4], z: 0.5 }));
    uniq(take(ix.streets, q, 12), s => s[0] + s[5]).slice(0, 5).forEach(s => out.push({ kind: 'street', title: s[0], sub: [s[5] || t('Street'), s[1]].filter(Boolean).join(' · '), x: s[3], y: s[4], z: 1.0 }));
    take(ix.pois, q, 5).forEach(p => out.push({ kind: 'poi', title: p[0], sub: [what(p[1]), p[4]].filter(Boolean).join(' · '), x: p[2], y: p[3], z: 1 }));
    hits = out;
    renderSearch();
  }

  function renderSearch() {
    results.hidden = false;
    results.innerHTML = hits.length ? hits.map((h, i) => `<button class="row" type="button" role="option" aria-selected="${i === sel}" data-i="${i}">
      ${h.kind === 'place' ? `<span class="num">${h.p.n}</span>` : icon({ street: 'road', poi: 'poi', area: 'area' }[h.kind] || 'target')}
      <span class="t"><b>${esc(h.title)}</b><span>${esc(h.sub)}</span></span></button>`).join('')
      : `<div class="empty">${t('noMatch')}</div>`;
  }

  function clearSpot() { if (spot) { v.removeOverlay(spot); spot = null; } }
  function pickSearch(h) {
    if (!h || h.kind === 'none') return;
    results.hidden = true;
    input.blur();
    if (h.kind === 'place') {
      openPlace(h.p);
      setOasisCoords(h.p.lat, h.p.lon, h.p.name);
      return;
    }
    if (!strip.hidden) closePlaces();
    clearSpot();
    spot = document.createElement('div');
    spot.className = 'spot';
    spot.innerHTML = `<b>${esc(h.title)}</b><i></i><u></u>`;
    v.addOverlay({ element: spot, location: base().imageToViewportCoordinates(h.x, h.y), placement: OpenSeadragon.Placement.BOTTOM });
    flyTo(h.x, h.y, fit(h.z));
    const [lon, lat] = h.lat ? [h.lon, h.lat] : px2ll(h.x, h.y);
    setOasisCoords(lat, lon, h.title);
  }

  function openSearch() { input.focus(); if (input.value) runSearch(); }
  input.addEventListener('focus', () => { loadIndex(); if (input.value.trim()) runSearch(); });
  input.addEventListener('input', () => { clearTimeout(searchT); searchT = setTimeout(runSearch, 110); });
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!hits.length) return;
      sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + hits.length) % hits.length;
      renderSearch();
    }
    if (e.key === 'Escape') { e.stopPropagation(); results.hidden = true; input.blur(); }
  });
  $('#px-search-form').addEventListener('submit', e => { e.preventDefault(); pickSearch(hits[sel] || hits.find(h => h.kind !== 'none')); });
  results.addEventListener('click', e => { const b = e.target.closest('.row'); if (b) pickSearch(hits[+b.dataset.i]); });
  $('.logo').addEventListener('click', e => {
    e.preventDefault();
    if (D) flyTo(D.width * 0.42, D.height * 0.45, 0.08);
  });

  // ---------------------------------------------------------------------------
  // OASIS 2.0 <-> Pixel Chennai Coordinate & Analysis Overlay Bridge
  // ---------------------------------------------------------------------------
  const svgOverlay = document.getElementById('px-oasis-svg');
  // Inside the analysis area the painted picture is greyed and faded: only the measured grey blocks count there
  const veil = document.createElement('div');
  veil.id = 'px-veil';
  svgOverlay?.before(veil);
  const KY = 110540, kx = lat => 111320 * Math.cos(lat * Math.PI / 180);
  const toLngLat = (x, y, lat, lon) => [lon + x / kx(lat), lat + y / KY];

  function imgToScreen(ix, iy) {
    const it = base();
    if (!it) return [0, 0];
    const p = v.viewport.pixelFromPoint(it.imageToViewportCoordinates(ix, iy), true);
    return [p.x, p.y];
  }
  function llToScreen(lon, lat) {
    if (!D) return [0, 0];
    const [ix, iy] = ll2px(lon, lat);
    return imgToScreen(ix, iy);
  }

  function setOasisCoords(lat, lon, name) {
    const latEl = document.getElementById('u-lat'), lonEl = document.getElementById('u-lon'), nameEl = document.getElementById('u-name'), placeEl = document.getElementById('u-place');
    if (!latEl || !lonEl) return;
    latEl.value = Number(lat).toFixed(5);
    lonEl.value = Number(lon).toFixed(5);
    if (nameEl) nameEl.value = name || 'Site';
    if (placeEl) placeEl.value = '';
    if (typeof window.placeMoved === 'function') window.placeMoved(false);
    drawOasisOverlay();
  }

  // Click on the map canvas -> sets OASIS site (and turns that zone into grey building volumes)
  v.addHandler('canvas-click', e => {
    if (!e.quick || !D || e.originalEvent.target.closest('.pin, .px-bldg')) return;
    const it = base();
    if (!it) return;
    const imgPt = it.viewportToImageCoordinates(v.viewport.pointFromPixel(e.position));
    const [lon, lat] = px2ll(imgPt.x, imgPt.y);
    if (window.oasisArea?.click(lat, lon) || window.oasisArea?.holds(lat, lon)) return;
    setOasisCoords(lat, lon, 'Site');
  });

  // Extrude a 2D screen footprint ring [(x,y), ...] by vertical screen height dz (in pixels)
  // into a clean 3D isometric building volume (shaded side walls + flat roof cap)
  function isoBuildingSvg(basePts, dz, bid, hMeters, isPick) {
    if (basePts.length < 3) return '';
    // Remove duplicate closing vertex if present
    const n = (basePts.length > 3 && Math.hypot(basePts[0][0] - basePts[basePts.length - 1][0], basePts[0][1] - basePts[basePts.length - 1][1]) < 0.5)
      ? basePts.length - 1 : basePts.length;
    if (n < 3) return '';

    const roofPts = [];
    for (let i = 0; i < n; i++) roofPts.push([basePts[i][0], basePts[i][1] - dz]);

    // exposure layer on: the block takes the colour of its heat exposure score (urban.js), walls a shade darker
    const tint = isPick ? null : window.exposureTint?.(bid);
    const shade = k => `rgb(${tint.map(c => Math.round(c * k)).join(',')})`;
    const roofFill = isPick
      ? '#ff6a1a'
      : tint ? shade(1) : hMeters >= 18 ? '#647084' : hMeters >= 9 ? '#94a0b4' : '#cbd5e1';
    const wallLight = isPick ? '#e05510' : tint ? shade(0.78) : '#788496';
    const wallDark  = isPick ? '#a83c06' : tint ? shade(0.55) : '#475161';
    const strokeCol = isPick ? '#ffffff' : '#1e2430';
    const strokeW   = isPick ? '1.6' : '0.75';

    // Collect vertical wall quads and sort back-to-front by average screen Y
    const walls = [];
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      const [x0, y0] = basePts[i], [x1, y1] = basePts[j];
      if (Math.hypot(x1 - x0, y1 - y0) < 0.8) continue;
      const avgY = (y0 + y1) * 0.5;
      // Sun from SW (left-bottom): edges facing left/bottom are sunlit, right/bottom are in shade
      const wallCol = (x1 - x0) >= 0 ? wallDark : wallLight;
      const qPts = `${x0.toFixed(1)},${y0.toFixed(1)} ${x1.toFixed(1)},${y1.toFixed(1)} ${x1.toFixed(1)},${(y1 - dz).toFixed(1)} ${x0.toFixed(1)},${(y0 - dz).toFixed(1)}`;
      walls.push({ avgY, svg: `<polygon points="${qPts}" fill="${wallCol}" stroke="${strokeCol}" stroke-width="0.55" stroke-linejoin="round"/>` });
    }
    walls.sort((a, b) => a.avgY - b.avgY);

    const roofStr = roofPts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ');
    return `<g class="px-bldg" data-bid="${esc(bid)}"><title>${hMeters} m · click to select this building</title>${walls.map(w => w.svg).join('')}<polygon points="${roofStr}" fill="${roofFill}" stroke="${strokeCol}" stroke-width="${strokeW}" stroke-linejoin="round"/></g>`;
  }

  function drawOasisOverlay() {
    if (!svgOverlay || !D || !opened || typeof window.place !== 'function') return;
    const pl = window.place();
    if (!Number.isFinite(pl.lat) || !Number.isFinite(pl.lon)) return;
    const r = pl.radius_m || 250;

    // 1. Solid grey analysis circle projected into isometric space (masks out background AI art inside the zone)
    // Outline of the area: the circle, the drawn zone, or the corners clicked so far (from urban.js)
    const drawing = !!window.oasisArea?.drawing();
    const outline = window.oasisArea ? window.oasisArea.ring()
      : Array.from({ length: 73 }, (_, i) => toLngLat(r * Math.sin(2 * Math.PI * i / 72), r * Math.cos(2 * Math.PI * i / 72), pl.lat, pl.lon));
    const ringPts = outline.map(([lon, lat]) => llToScreen(lon, lat).map(n => n.toFixed(1)).join(','));
    if (drawing) {
      if (veil) veil.style.clipPath = 'polygon(0 0)';
      svgOverlay.innerHTML = `<polyline points="${ringPts.join(' ')}" fill="none" stroke="#ff6a1a" stroke-width="2.4"/>`
        + ringPts.map(s => { const [x, y] = s.split(','); return `<circle cx="${x}" cy="${y}" r="5" fill="#ff6a1a" stroke="#fff" stroke-width="2"/>`; }).join('');
      return;
    }
    const [cx, cy] = llToScreen(pl.lon, pl.lat);
    // Screen pixels per vertical meter at current zoom
    const pxPerMeter = risePerMetre(pl.lon, pl.lat);

    const volumes = [];
    const u = window.urban;
    if (u && (u.footprints || (u.buildings && u.buildings.length))) {
      const pickedId = u.picked?.id;
      if (u.footprints && u.footprints.size) {
        for (const b of u.footprints.values()) {
          const isPick = pickedId === b.id;
          const h = Math.max(3, b.h || 6);
          const dz = Math.max(2, h * pxPerMeter);
          // Only extrude the primary (largest) ring per building to prevent tile-split duplicates
          const ring = b.pieces[0];
          if (!ring) continue;
          const basePts = ring.map(([lon, lat]) => llToScreen(lon, lat));
          const maxY = Math.max(...basePts.map(p => p[1]));
          volumes.push({ sortY: maxY + (isPick ? 1e5 : 0), svg: isoBuildingSvg(basePts, dz, b.id, h, isPick) });
        }
      } else if (u.buildings) {
        u.buildings.filter(b => b.inside).forEach((b, idx) => {
          const bid = b.id || `osm_${idx}`;
          const isPick = pickedId === bid;
          const h = Math.max(3, Math.round((b.sat_height_m || b.height_m || 6) * 10) / 10);
          const dz = Math.max(2, h * pxPerMeter);
          const basePts = b.xy.map(([x, y]) => {
            const [lon, lat] = toLngLat(x, y, pl.lat, pl.lon);
            return llToScreen(lon, lat);
          });
          const maxY = Math.max(...basePts.map(p => p[1]));
          volumes.push({ sortY: maxY + (isPick ? 1e5 : 0), svg: isoBuildingSvg(basePts, dz, bid, h, isPick) });
        });
      }
    }
    // Painter's algorithm: draw buildings from back (smallest screen Y) to front (largest screen Y)
    volumes.sort((a, b) => a.sortY - b.sortY);
    const bldgsSvg = volumes.map(v => v.svg).join('');

    // Sight-line rays to shading neighbours
    let raysSvg = '';
    if (u) {
      const b = u.site?.building;
      const mine = b && u.picked && Math.abs(b.x_m - u.picked.x) < 0.1 && Math.abs(b.y_m - u.picked.y) < 0.1;
      const rays = (mine ? u.site.surroundings?.rays : u.picked ? [] : u.around?.rays) || [];
      const [ox, oy] = mine ? [b.x_m, b.y_m] : [0, 0];
      rays.filter(ray => ray.gap_m !== null && ray.gap_m <= 30).forEach(ray => {
        const a = ray.bearing * Math.PI / 180, e = ray.edge_m || 0;
        const [lon0, lat0] = toLngLat(ox + Math.sin(a) * e, oy + Math.cos(a) * e, pl.lat, pl.lon);
        const [lon1, lat1] = toLngLat(ox + Math.sin(a) * (e + ray.gap_m), oy + Math.cos(a) * (e + ray.gap_m), pl.lat, pl.lon);
        const [x0, y0] = llToScreen(lon0, lat0), [x1, y1] = llToScreen(lon1, lat1);
        raysSvg += `<line x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}" stroke="#00d1ff" stroke-width="2.5"/>`;
      });
    }

    if (veil) veil.style.clipPath = `polygon(${ringPts.map(s => s.split(',').map(n => n + 'px').join(' ')).join(',')})`;
    svgOverlay.innerHTML = `
      <polygon points="${ringPts.join(' ')}" fill="none" stroke="#ff6a1a" stroke-width="2.2" stroke-dasharray="6 4"/>
      ${bldgsSvg}
      ${raysSvg}
      <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="5.5" fill="#ff6a1a" stroke="#ffffff" stroke-width="2"/>
    `;
  }

  // ---------------------------------------------------------------------------
  // Corrections. The painting follows the street map's height tags, and some are
  // wrong (a whole compound tagged as one 99 m building is painted as one giant
  // block). check_map_heights.py compares the tags with the satellite heights and
  // lists the bad ones in px/fixes.json. Here each one is painted over with ground
  // colour and the blocks the satellite shows are drawn in its place.
  // ---------------------------------------------------------------------------
  const fixSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  fixSvg.id = 'px-fix-svg';
  fixSvg.setAttribute('aria-hidden', 'true');
  veil.before(fixSvg);
  const FIX_GROUND = '#e3d9c3', FIX_MIN_ZOOM = 0.05, FIX_RISE = 1.12;      // the cover reaches a little above the painted block
  const FIX_TONES = [['#f3d9b1', '#d9bb8e', '#b99a6e'], ['#f6c3a6', '#dd9f80', '#b97d62'], ['#bfe0c8', '#9cc4a8', '#7aa487'],
                     ['#b9d6ee', '#96b7d3', '#7596b3'], ['#f4e3a0', '#d9c67c', '#b6a35f'], ['#e3cdea', '#c3a9cd', '#a087ab']];
  // Off (user, 2026-11-16): the flat-colour blocks do not match the painting and some sit wrong.
  // The list in px/fixes.json stays as the record of where the painting is wrong.
  const FIX_DRAW = false;
  let fixes = [];
  const pts = a => a.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ');
  // Screen pixels per metre of height at a place, worked out from how the picture lays the
  // ground down. A parallel view from elevation angle e shows the ground at full scale s
  // across the view and s * sin(e) along it; a metre of height then shows as s * cos(e).
  function risePerMetre(lon, lat) {
    const [cx, cy] = llToScreen(lon, lat), [ex, ey] = llToScreen(lon + 10 / kx(lat), lat), [nx, ny] = llToScreen(lon, lat + 10 / KY);
    const a = (ex - cx) / 10, b = (nx - cx) / 10, c = (ey - cy) / 10, d = (ny - cy) / 10;      // ground metres -> screen pixels
    const q = a * a + b * b + c * c + d * d, det = Math.abs(a * d - b * c), root = Math.sqrt(Math.max(0, q * q - 4 * det * det));
    const big = Math.sqrt((q + root) / 2), small = Math.sqrt(Math.max(0, (q - root) / 2));
    return Math.sqrt(Math.max(0, big * big - small * small));
  }
  // Everything a block of this outline and height covers on screen, as one flat shape
  function silhouette(base, dz, fill) {
    const roof = base.map(([x, y]) => [x, y - dz]);
    let s = `<polygon points="${pts(base)}" fill="${fill}" stroke="${fill}" stroke-width="3"/><polygon points="${pts(roof)}" fill="${fill}" stroke="${fill}" stroke-width="3"/>`;
    for (let i = 0; i < base.length - 1; i++) s += `<polygon points="${pts([base[i], base[i + 1], roof[i + 1], roof[i]])}" fill="${fill}" stroke="${fill}" stroke-width="3"/>`;
    return s;
  }
  function block(base, dz, [roofCol, light, dark]) {
    const n = base.length - 1, walls = [];
    for (let i = 0; i < n; i++) {
      const [x0, y0] = base[i], [x1, y1] = base[i + 1];
      walls.push({ y: (y0 + y1) / 2, svg: `<polygon points="${pts([[x0, y0], [x1, y1], [x1, y1 - dz], [x0, y0 - dz]])}" fill="${x1 - x0 >= 0 ? dark : light}"/>` });
    }
    walls.sort((a, b) => a.y - b.y);
    return walls.map(w => w.svg).join('') + `<polygon points="${pts(base.map(([x, y]) => [x, y - dz]))}" fill="${roofCol}" stroke="#6b5f4c" stroke-width=".6"/>`;
  }
  function drawFixes() {
    if (!D || !opened) return;
    const W = wrap.clientWidth, H = wrap.clientHeight;
    let out = '';
    if (centre()[2] >= FIX_MIN_ZOOM) for (const f of fixes) {
      const [cx, cy] = llToScreen(f.lon, f.lat);
      if (cx < -900 || cy < -900 || cx > W + 900 || cy > H + 900) continue;
      const k = risePerMetre(f.lon, f.lat);
      const plot = f.ring.map(([lon, lat]) => llToScreen(lon, lat));
      // only what the wrong block covered is redrawn: its shape on screen clips the patch
      const id = 'fix' + f.id.replace(/\W/g, ''), shape = silhouette(plot, f.tag_m * k * FIX_RISE, FIX_GROUND);
      const blocks = f.blocks.map((b, i) => { const base = b.ring.map(([lon, lat]) => llToScreen(lon, lat)); return { base, h: b.h, i, y: Math.max(...base.map(q => q[1])) }; });
      blocks.sort((a, b) => a.y - b.y);
      out += `<clipPath id="${id}">${shape}</clipPath><g clip-path="url(#${id})">${shape}${blocks.map(b => block(b.base, b.h * k, FIX_TONES[b.i % FIX_TONES.length])).join('')}</g>`
           + `<polygon points="${pts(plot)}" fill="none" stroke="#8a7a5c" stroke-width="1.2" stroke-dasharray="5 4"><title>Corrected: the street map says ${f.tag_m} m here, the satellite shows ${f.satellite_top_m} m (${f.flag})</title></polygon>`;
    }
    fixSvg.innerHTML = out;
  }
  let fixFrame = 0;
  v.addHandler('update-viewport', () => { cancelAnimationFrame(fixFrame); fixFrame = requestAnimationFrame(drawFixes); });
  fetch('/px/fixes.json').then(r => r.ok ? r.json() : null).then(d => { fixes = FIX_DRAW ? (d?.fixes || []).filter(f => f.apply) : []; drawFixes(); }).catch(() => {});

  svgOverlay?.addEventListener('click', e => {
    const polyEl = e.target.closest('.px-bldg');
    if (!polyEl) return;
    e.stopPropagation();
    const bid = polyEl.dataset.bid;
    if (bid && typeof window.pickBuilding === 'function') {
      window.pickBuilding(bid);
      drawOasisOverlay();
    }
  });

  function syncAreaFromOasis(fly, instant) {
    if (!D || !opened || typeof window.place !== 'function') return;
    const pl = window.place();
    if (!Number.isFinite(pl.lat) || !Number.isFinite(pl.lon)) return;
    drawOasisOverlay();
    if (fly) {
      const [ix, iy] = ll2px(pl.lon, pl.lat), r = pl.radius_m || 250;
      const [ex, ey] = ll2px(pl.lon + r / kx(pl.lat), pl.lat + r / KY);                // r metres to the north-east
      const span = 2.3 * Math.hypot(ex - ix, ey - iy);          // picture pixels across the area, with a margin
      flyTo(ix, iy, Math.min(wrap.clientWidth, wrap.clientHeight) / span, instant);
    }
  }

  // The painted tiles live on pixelchennai.com's server. If they stop arriving, OASIS's own
  // map (built from open data, served from here) takes over, so the tool keeps working.
  let tilesOk = 0, tilesLost = 0, fellBack = false;
  function fallBack() {
    if (fellBack) return;
    fellBack = true;
    toggle3dMode(true);
    if (typeof window.toast === 'function') window.toast('The painted map could not be loaded', { detail: "Showing OASIS's own map instead. The readings are the same.", duration: 8000 });
  }
  v.addHandler('tile-loaded', () => { tilesOk++; });
  v.addHandler('tile-load-failed', () => { if (++tilesLost >= 6 && !tilesOk) fallBack(); });
  v.addHandler('open-failed', fallBack);

  // The map starts hidden behind the landing page: place the view once it has a size
  // and again whenever its box changes (the viewer loses its place when the panel below it grows)
  let refit = 0;
  new ResizeObserver(() => {
    clearTimeout(refit);
    if (wrap.clientWidth >= 50 && D && opened) refit = setTimeout(() => syncAreaFromOasis(true, true), 80);
  }).observe(wrap);

  // Expose bridge methods so frontend/urban.js keeps Pixel Chennai in lockstep
  window.pxOasis = {
    syncArea: syncAreaFromOasis,
    drawUrban: drawOasisOverlay,
    toggle3d: toggle3dMode,
  };
})();
