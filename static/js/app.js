document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('download-form');
  const urlInput = document.getElementById('url-input');
  const clearBtn = document.getElementById('clear-btn');
  const pasteBtn = document.getElementById('paste-btn');
  const submitBtn = document.getElementById('submit-btn');
  const statusContainer = document.getElementById('status-container');
  const loadingCard = document.getElementById('loading-card');
  const resultCard = document.getElementById('result-card');

  // Chips
  const chipTiktok = document.getElementById('chip-tiktok');
  const chipYoutube = document.getElementById('chip-youtube');
  const chipInstagram = document.getElementById('chip-instagram');
  const chipOther = document.getElementById('chip-other');

  // Result elements
  const mediaThumb = document.getElementById('media-thumb');
  const mediaBadge = document.getElementById('media-badge');
  const mediaAuthor = document.getElementById('media-author');
  const mediaTitle = document.getElementById('media-title');
  const downloadButtonsContainer = document.getElementById('download-buttons-container');
  const galleryContainer = document.getElementById('gallery-container');
  const galleryGrid = document.getElementById('gallery-grid');
  const galleryCount = document.getElementById('gallery-count');
  const bulkDownloadBar = document.getElementById('bulk-download-bar');
  const bulkZipBtn = document.getElementById('bulk-zip-btn');
  const bulkSeqBtn = document.getElementById('bulk-seq-btn');
  const bulkProgressWrap = document.getElementById('bulk-progress-wrap');
  const bulkProgressText = document.getElementById('bulk-progress-text');
  const bulkProgressPct = document.getElementById('bulk-progress-pct');
  const bulkProgressBar = document.getElementById('bulk-progress-bar');

  let currentCarouselItems = [];
  let currentCarouselTitle = 'sultenginfo_carousel';
  let isBulkDownloading = false;

  // Reusable SVG Icons (100% Reliable, zero external CDN dependencies)
  const SVGS = {
    download: `<svg viewBox="0 0 24 24" class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
    archive: `<svg viewBox="0 0 24 24" class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8v13H3V8"/><path d="M1 3h22v5H1z"/><path d="M10 12h4"/></svg>`,
    video: `<svg viewBox="0 0 24 24" class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="12" x="2" y="6" rx="2"/><path d="m22 7-6 5 6 5V7z"/></svg>`,
    music: `<svg viewBox="0 0 24 24" class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`,
    image: `<svg viewBox="0 0 24 24" class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/></svg>`,
    spinner: `<svg viewBox="0 0 24 24" class="w-4 h-4 animate-spin text-yellow-400" fill="none" stroke="currentColor" stroke-width="2"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path></svg>`,
    alert: `<svg viewBox="0 0 24 24" class="w-4 h-4 shrink-0 text-red-400" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`,
    info: `<svg viewBox="0 0 24 24" class="w-4 h-4 shrink-0 text-amber-400" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`
  };

  // Thumbnail fallback logic with Proxy retry
  if (mediaThumb) {
    mediaThumb.onerror = () => {
      const orig = mediaThumb.dataset.origSrc;
      if (orig && !mediaThumb.dataset.retried) {
        mediaThumb.dataset.retried = '1';
        mediaThumb.src = `/api/proxy-thumb?url=${encodeURIComponent(orig)}`;
      } else {
        mediaThumb.src = '/static/logo_red.png';
        mediaThumb.className = 'w-full h-full object-contain p-4 bg-slate-900';
      }
    };
  }

  function updatePlatformChips(url) {
    const u = (url || '').toLowerCase();
    
    // Reset all chips
    [chipTiktok, chipYoutube, chipInstagram, chipOther].forEach(chip => {
      if (chip) {
        chip.className = 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs font-medium text-slate-400 transition-all duration-300';
      }
    });

    if (u.includes('tiktok.com')) {
      if (chipTiktok) chipTiktok.className = 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-cyan-950/80 border border-cyan-500/50 text-xs font-bold text-cyan-300 shadow-md shadow-cyan-500/20';
    } else if (u.includes('youtube.com') || u.includes('youtu.be')) {
      if (chipYoutube) chipYoutube.className = 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-950/80 border border-red-500/50 text-xs font-bold text-red-300 shadow-md shadow-red-500/20';
    } else if (u.includes('instagram.com') || u.includes('instagr.am')) {
      if (chipInstagram) chipInstagram.className = 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-pink-950/80 border border-pink-500/50 text-xs font-bold text-pink-300 shadow-md shadow-pink-500/20';
    } else if (u.includes('facebook.com') || u.includes('twitter.com') || u.includes('x.com')) {
      if (chipOther) chipOther.className = 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-950/80 border border-blue-500/50 text-xs font-bold text-blue-300 shadow-md shadow-blue-500/20';
    }
  }

  // Handle URL input typing and Clear Button visibility
  urlInput.addEventListener('input', (e) => {
    const val = e.target.value.trim();
    if (clearBtn) {
      clearBtn.classList.toggle('hidden', val.length === 0);
    }
    updatePlatformChips(val);
  });

  // Clear button click listener
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      urlInput.value = '';
      clearBtn.classList.add('hidden');
      updatePlatformChips('');
      hideStatus();
      urlInput.focus();
    });
  }

  // Paste from clipboard button
  pasteBtn.addEventListener('click', async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        urlInput.value = text.trim();
        if (clearBtn) clearBtn.classList.remove('hidden');
        updatePlatformChips(urlInput.value);
        urlInput.focus();
      }
    } catch (err) {
      showStatus('Harap izinkan akses clipboard pada browser Anda atau tempel manual (Ctrl+V).', 'warning');
    }
  });

  function showStatus(message, type = 'error') {
    statusContainer.classList.remove('hidden');
    if (type === 'error') {
      statusContainer.className = 'mt-3 text-xs md:text-sm px-3.5 py-2.5 rounded-xl flex items-center gap-2 bg-red-950/70 border border-red-500/40 text-red-300';
      statusContainer.innerHTML = `${SVGS.alert}<span>${message}</span>`;
    } else {
      statusContainer.className = 'mt-3 text-xs md:text-sm px-3.5 py-2.5 rounded-xl flex items-center gap-2 bg-amber-950/70 border border-amber-500/40 text-amber-300';
      statusContainer.innerHTML = `${SVGS.info}<span>${message}</span>`;
    }
  }

  function hideStatus() {
    statusContainer.classList.add('hidden');
    statusContainer.innerHTML = '';
  }

  // Universal Direct Downloader
  async function downloadDirect(url, filename, btn) {
    // Also clear input when download is initiated to facilitate new downloads
    if (urlInput) urlInput.value = '';
    if (clearBtn) clearBtn.classList.add('hidden');
    updatePlatformChips('');

    // If external converter, open directly
    if (url.includes('y2mate') || url.includes('ssyoutube') || url.includes('loader.to')) {
      window.open(url, '_blank');
      return;
    }

    const originalHtml = btn ? btn.innerHTML : null;
    if (btn) {
      btn.innerHTML = `<div class="flex items-center gap-2">${SVGS.spinner}<span class="text-xs">Mengunduh...</span></div>`;
    }

    try {
      // 1. Try fetch blob for seamless native save
      const res = await fetch(url, { mode: 'cors' });
      if (res.ok) {
        const blob = await res.blob();
        const blobUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = blobUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => {
          document.body.removeChild(a);
          window.URL.revokeObjectURL(blobUrl);
        }, 1500);

        if (btn) btn.innerHTML = originalHtml;
        return;
      }
    } catch (e) {
      console.log('CORS fetch fallback triggered:', e);
    }

    // 2. Direct browser trigger (open/save in new window)
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
    }, 1000);

    if (btn) btn.innerHTML = originalHtml;
  }

  // Handle Form Submit
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const url = urlInput.value.trim();

    if (!url) {
      showStatus('Silakan tempel atau masukkan link media terlebih dahulu.');
      return;
    }

    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      showStatus('Format link tidak valid. Pastikan link diawali dengan http:// atau https://');
      return;
    }

    hideStatus();
    resultCard.classList.add('hidden');
    loadingCard.classList.remove('hidden');
    submitBtn.disabled = true;
    submitBtn.classList.add('opacity-70', 'cursor-not-allowed');

    try {
      const response = await fetch('/api/resolve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.message || 'Gagal memproses link tersebut.');
      }

      displayResult(data);
    } catch (err) {
      showStatus(err.message || 'Terjadi kesalahan saat memproses link. Coba periksa kembali link Anda.');
    } finally {
      loadingCard.classList.add('hidden');
      submitBtn.disabled = false;
      submitBtn.classList.remove('opacity-70', 'cursor-not-allowed');
    }
  });

  function sanitizeFilename(name, ext) {
    const clean = (name || 'sultenginfo_media').replace(/[^\w\s\-\.\(\)]/gi, '').trim().slice(0, 50) || 'media';
    return clean.endsWith(`.${ext}`) ? clean : `${clean}.${ext}`;
  }

  function triggerBlobDownload(blob, filename) {
    const blobUrl = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.style.display = 'none';
    a.href = blobUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
    }, 1500);
  }

  // Fetch file as Blob: tries direct CORS first, then falls back to same-origin proxy
  async function fetchBlobWithFallback(url) {
    try {
      const res = await fetch(url, { mode: 'cors' });
      if (res.ok) {
        const blob = await res.blob();
        if (blob && blob.size > 0) return blob;
      }
    } catch (e) {
      // Fallback to proxy below
    }

    try {
      const proxyRes = await fetch(`/api/proxy-thumb?url=${encodeURIComponent(url)}`);
      if (proxyRes.ok) {
        const blob = await proxyRes.blob();
        if (blob && blob.size > 0) return blob;
      }
    } catch (e) {
      console.log('Proxy fetch failed:', e);
    }
    return null;
  }

  function setBulkProgress(visible, text = '', pct = 0) {
    if (!bulkProgressWrap) return;
    if (!visible) {
      bulkProgressWrap.classList.add('hidden');
      return;
    }
    bulkProgressWrap.classList.remove('hidden');
    if (bulkProgressText) bulkProgressText.textContent = text;
    if (bulkProgressPct) bulkProgressPct.textContent = `${Math.round(pct)}%`;
    if (bulkProgressBar) bulkProgressBar.style.width = `${Math.min(100, Math.max(0, pct))}%`;
  }

  function setBulkButtonsDisabled(disabled) {
    [bulkZipBtn, bulkSeqBtn].forEach(b => {
      if (!b) return;
      b.disabled = disabled;
      b.classList.toggle('opacity-60', disabled);
      b.classList.toggle('cursor-not-allowed', disabled);
    });
  }

  // Build normalized list of carousel items (supports both photos and mixed photo+video carousels)
  function extractCarouselItems(data) {
    const baseName = data.title || 'sultenginfo_carousel';
    const images = data.images || [];
    const downloads = data.downloads || [];
    const isCarousel = data.type === 'multiple_images' || data.type === 'multiple' || images.length > 1;
    if (!isCarousel) return [];

    // TikTok photo slides: images[] holds all photo slides
    if (data.platform === 'tiktok' && images.length > 1) {
      return images.map((imgUrl, idx) => ({
        url: imgUrl,
        thumb: imgUrl,
        ext: 'jpg',
        isVideo: false,
        filename: sanitizeFilename(`${baseName}_slide_${String(idx + 1).padStart(2, '0')}`, 'jpg')
      }));
    }

    // Instagram / general carousel: downloads[] holds exact media (both photos and videos)
    const slideDownloads = downloads.filter(dl => {
      const ext = (dl.ext || '').toLowerCase();
      return ext !== 'mp3' && ext !== 'm4a';
    });

    if (slideDownloads.length > 1) {
      return slideDownloads.map((dl, idx) => {
        const ext = (dl.ext || 'jpg').toLowerCase();
        const isVideo = ['mp4', 'webm', 'mov'].includes(ext);
        return {
          url: dl.url,
          thumb: images[idx] || (!isVideo ? dl.url : data.thumbnail || '/static/logo_red.png'),
          ext,
          isVideo,
          filename: sanitizeFilename(`${baseName}_slide_${String(idx + 1).padStart(2, '0')}`, ext)
        };
      });
    }

    if (images.length > 1) {
      return images.map((imgUrl, idx) => ({
        url: imgUrl,
        thumb: imgUrl,
        ext: 'jpg',
        isVideo: false,
        filename: sanitizeFilename(`${baseName}_slide_${String(idx + 1).padStart(2, '0')}`, 'jpg')
      }));
    }

    return [];
  }

  async function downloadCarouselAsZip(items, title, triggerBtn = null) {
    if (!items.length || isBulkDownloading) return;

    // Fallback to sequential download if JSZip failed to load
    if (typeof window.JSZip === 'undefined') {
      await downloadCarouselSequential(items);
      return;
    }

    isBulkDownloading = true;
    setBulkButtonsDisabled(true);
    const origTriggerHtml = triggerBtn ? triggerBtn.innerHTML : null;
    if (triggerBtn) {
      triggerBtn.disabled = true;
      triggerBtn.innerHTML = `<div class="flex items-center justify-center gap-2">${SVGS.spinner}<span>Memproses ZIP...</span></div>`;
    }

    const zip = new window.JSZip();
    const failedItems = [];
    let addedCount = 0;

    try {
      for (let i = 0; i < items.length; i++) {
        const item = items[i];
        const pct = ((i) / items.length) * 85;
        setBulkProgress(true, `Mengunduh slide ${i + 1} dari ${items.length}...`, pct);

        const blob = await fetchBlobWithFallback(item.url);
        if (blob) {
          zip.file(item.filename, blob);
          addedCount++;
        } else {
          failedItems.push(item);
        }
      }

      if (addedCount > 0) {
        setBulkProgress(true, `Mengemas ${addedCount} file ke dalam ZIP...`, 92);
        const zipBlob = await zip.generateAsync({ type: 'blob' });
        const zipName = sanitizeFilename(`${title || 'sultenginfo_carousel'}_all`, 'zip');
        triggerBlobDownload(zipBlob, zipName);
        setBulkProgress(true, `Selesai! ${addedCount} file berhasil dikemas ke ${zipName}`, 100);
      }

      // Download any items that couldn't be fetched into ZIP directly
      if (failedItems.length > 0) {
        for (const item of failedItems) {
          await downloadDirect(item.url, item.filename, null);
          await new Promise(r => setTimeout(r, 450));
        }
      }
    } catch (err) {
      showStatus('Gagal membuat file ZIP. Mencoba unduh satu per satu...', 'warning');
      await downloadCarouselSequential(items);
    } finally {
      isBulkDownloading = false;
      setBulkButtonsDisabled(false);
      if (triggerBtn && origTriggerHtml) {
        triggerBtn.disabled = false;
        triggerBtn.innerHTML = origTriggerHtml;
      }
      setTimeout(() => setBulkProgress(false), 4000);
    }
  }

  async function downloadCarouselSequential(items) {
    if (!items.length || isBulkDownloading) return;
    isBulkDownloading = true;
    setBulkButtonsDisabled(true);

    try {
      for (let i = 0; i < items.length; i++) {
        const item = items[i];
        const pct = ((i + 1) / items.length) * 100;
        setBulkProgress(true, `Mengunduh slide ${i + 1} dari ${items.length}...`, pct);

        const blob = await fetchBlobWithFallback(item.url);
        if (blob) {
          triggerBlobDownload(blob, item.filename);
        } else {
          await downloadDirect(item.url, item.filename, null);
        }

        if (i < items.length - 1) {
          await new Promise(r => setTimeout(r, 500));
        }
      }
      setBulkProgress(true, `Selesai mengunduh ${items.length} file!`, 100);
    } finally {
      isBulkDownloading = false;
      setBulkButtonsDisabled(false);
      setTimeout(() => setBulkProgress(false), 3500);
    }
  }

  if (bulkZipBtn) {
    bulkZipBtn.addEventListener('click', () => {
      downloadCarouselAsZip(currentCarouselItems, currentCarouselTitle, bulkZipBtn);
    });
  }

  if (bulkSeqBtn) {
    bulkSeqBtn.addEventListener('click', () => {
      downloadCarouselSequential(currentCarouselItems);
    });
  }

  function displayResult(data) {
    // 1. CLEAR INPUT SO USER CAN EASILY ENTER NEXT LINK
    urlInput.value = '';
    if (clearBtn) clearBtn.classList.add('hidden');
    updatePlatformChips('');
    setBulkProgress(false);

    mediaTitle.textContent = data.title || 'Tanpa Judul';
    mediaAuthor.textContent = data.author || data.platform.toUpperCase();
    mediaBadge.textContent = data.platform.toUpperCase();

    // 2. THUMBNAIL PREVIEW WITH RETRY & PROXY FALLBACK
    if (data.thumbnail) {
      mediaThumb.dataset.origSrc = data.thumbnail;
      delete mediaThumb.dataset.retried;
      mediaThumb.src = data.thumbnail;
      mediaThumb.className = 'w-full h-full object-cover';
      mediaThumb.classList.remove('hidden');
    } else {
      mediaThumb.src = '/static/logo_red.png';
      mediaThumb.className = 'w-full h-full object-contain p-4 bg-slate-900';
    }

    // Extract carousel items for bulk download
    currentCarouselItems = extractCarouselItems(data);
    currentCarouselTitle = data.title || 'sultenginfo_carousel';

    // 3. POPULATE DOWNLOAD BUTTONS WITH CRISP INLINE SVGS
    downloadButtonsContainer.innerHTML = '';
    const downloads = data.downloads || [];

    // Prominent Bulk ZIP Button at top when carousel has 2+ items
    if (currentCarouselItems.length > 1) {
      const bulkTopBtn = document.createElement('button');
      bulkTopBtn.type = 'button';
      bulkTopBtn.className = 'sm:col-span-2 w-full flex items-center justify-between px-4 py-3.5 rounded-xl bg-gradient-to-r from-red-600 via-orange-500 to-yellow-500 hover:from-red-500 hover:via-orange-400 hover:to-yellow-400 text-white font-bold text-xs md:text-sm transition shadow-lg shadow-red-600/25 active:scale-[0.99] text-left';
      bulkTopBtn.innerHTML = `
        <div class="flex items-center gap-2.5">
          <div class="w-8 h-8 rounded-lg bg-white/15 flex items-center justify-center text-white">
            ${SVGS.archive}
          </div>
          <div class="text-left">
            <div class="font-bold text-white text-xs sm:text-sm">Unduh Semua Carousel (${currentCarouselItems.length} Slide - ZIP)</div>
            <div class="text-[10px] text-yellow-100/90 uppercase">Download Massal • 1 Klik Semua Foto/Video</div>
          </div>
        </div>
        <div class="text-white">
          ${SVGS.download}
        </div>
      `;
      bulkTopBtn.addEventListener('click', () => {
        downloadCarouselAsZip(currentCarouselItems, currentCarouselTitle, bulkTopBtn);
      });
      downloadButtonsContainer.appendChild(bulkTopBtn);
    }

    if (downloads.length === 0) {
      downloadButtonsContainer.innerHTML = '<p class="text-xs text-slate-400 col-span-2">Tidak ditemukan link unduhan langsung.</p>';
    } else {
      downloads.forEach(dl => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'w-full flex items-center justify-between px-4 py-3 rounded-xl bg-slate-950 border border-slate-800 hover:border-red-500/60 hover:bg-red-950/20 text-slate-100 font-medium text-xs md:text-sm transition group shadow-sm text-left';
        
        let iconSvg = SVGS.video;
        const ext = (dl.ext || 'mp4').toLowerCase();
        if (ext === 'mp3' || ext === 'm4a') {
          iconSvg = SVGS.music;
        } else if (ext === 'jpg' || ext === 'png' || ext === 'webp' || (dl.quality && (dl.quality.toLowerCase().includes('photo') || dl.quality.toLowerCase().includes('image')))) {
          iconSvg = SVGS.image;
        }

        btn.innerHTML = `
          <div class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded-lg bg-slate-900 flex items-center justify-center text-orange-400 group-hover:bg-gradient-to-r group-hover:from-red-600 group-hover:to-orange-500 group-hover:text-white transition">
              ${iconSvg}
            </div>
            <div class="text-left">
              <div class="font-semibold text-slate-200 text-xs">${dl.label}</div>
              <div class="text-[10px] text-slate-500 uppercase">${dl.quality} • ${ext}</div>
            </div>
          </div>
          <div class="text-slate-400 group-hover:text-yellow-400 transition">
            ${SVGS.download}
          </div>
        `;

        const filename = sanitizeFilename(data.title || 'sultenginfo_media', ext);
        btn.addEventListener('click', () => {
          downloadDirect(dl.url, filename, btn);
        });

        downloadButtonsContainer.appendChild(btn);
      });
    }

    // 4. HANDLE IMAGE GALLERY (Instagram Carousel / TikTok Photo Slides)
    const galleryItems = currentCarouselItems.length > 0
      ? currentCarouselItems
      : (data.images || []).map((imgUrl, idx) => ({
          url: imgUrl,
          thumb: imgUrl,
          ext: 'jpg',
          isVideo: false,
          filename: sanitizeFilename(`${data.title || 'sultenginfo_foto'}_slide_${idx + 1}`, 'jpg')
        }));

    if (galleryItems.length > 0) {
      galleryContainer.classList.remove('hidden');
      galleryGrid.innerHTML = '';

      if (galleryCount) {
        galleryCount.textContent = `${galleryItems.length} item`;
      }
      if (bulkDownloadBar) {
        bulkDownloadBar.classList.toggle('hidden', currentCarouselItems.length < 2);
      }

      galleryItems.forEach((slide, index) => {
        const item = document.createElement('div');
        item.className = 'relative group aspect-square rounded-xl overflow-hidden bg-slate-950 border border-slate-800 shadow-sm';

        const typeBadge = slide.isVideo
          ? `<span class="absolute top-2 left-2 px-2 py-0.5 rounded-md bg-red-600/90 text-white text-[10px] font-bold uppercase shadow">Video</span>`
          : `<span class="absolute top-2 left-2 px-2 py-0.5 rounded-md bg-slate-900/80 text-slate-200 text-[10px] font-bold">#${index + 1}</span>`;

        item.innerHTML = `
          <img src="${slide.thumb}" alt="Slide ${index + 1}" referrerpolicy="no-referrer" class="w-full h-full object-cover transition duration-300 group-hover:scale-105" loading="lazy">
          ${typeBadge}
          <div class="absolute inset-0 bg-slate-950/70 opacity-0 group-hover:opacity-100 transition-opacity flex flex-col items-center justify-center p-2 gap-2">
            <span class="text-[11px] font-bold text-white">${slide.isVideo ? 'Video' : 'Foto'} #${index + 1}</span>
            <button type="button" class="px-3 py-1.5 rounded-lg bg-gradient-to-r from-red-600 to-orange-500 hover:from-red-500 hover:to-orange-400 text-white font-semibold text-xs flex items-center gap-1.5 shadow-lg active:scale-95 transition">
              ${SVGS.download}
              <span>Unduh</span>
            </button>
          </div>
        `;

        const imgEl = item.querySelector('img');
        imgEl.onerror = () => {
          if (!imgEl.dataset.retried) {
            imgEl.dataset.retried = '1';
            imgEl.src = `/api/proxy-thumb?url=${encodeURIComponent(slide.thumb)}`;
          } else {
            imgEl.src = '/static/logo_red.png';
          }
        };

        const dlBtn = item.querySelector('button');
        dlBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          downloadDirect(slide.url, slide.filename, dlBtn);
        });

        galleryGrid.appendChild(item);
      });
    } else {
      galleryContainer.classList.add('hidden');
      galleryGrid.innerHTML = '';
      if (bulkDownloadBar) bulkDownloadBar.classList.add('hidden');
    }

    resultCard.classList.remove('hidden');
    resultCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
});
