(() => {
  const state = {
    meta: null,
    slides: [], // { uid, imageId, name, width, height, url, thumbUrl, photoEffect, transitionAfter, duration, imgEl }
    timingMode: "auto",
    totalDuration: 30,
    defaultPhotoEffect: "auto_mix",
    defaultTransition: "cross_dissolve",
    transitionDuration: 0.6,
    aspectRatio: "9:16",
    layoutMode: "blur_bg_rounded",
    activeLayoutCategory: "Tất cả",
    colorFilter: "original",
    filterIntensity: 100,
    activeFilterCategory: "Tất cả",
    particles: "none",
    activeParticleCategory: "Tất cả",
    fps: 30,
    introOutro: "fade_black",
    themedFrame: "none",
    blendOverlay: "none",
    blendOverlayOpacity: 65,
    activePresetId: "custom",
    audio: null, // Audio 1: { id, name, url, duration, peaks }
    audioStartSec: 0,
    audioEndSec: null, // null = auto match videoDuration (clamped to audioDuration)
    audioVolume: 1.0,
    audio1Muted: false,
    videoVolume: 1.0,
    audioDurationSec: 0,
    audioPeaks: [],
    audioFade: true,
    audioDemoPlaying: false,
    audioDemoRafId: null,
    audio2: {
      data: null,
      startSec: 0,
      endSec: null,
      volume: 0.5,
      muted: false,
      durationSec: 0,
      peaks: [],
      demoPlaying: false,
      demoRafId: null,
      fullTrackCues: [],
    },
    lyricSource: "audio1", // "audio1" | "audio2"
    autoSyncDuration: true,
    beatInfo: { bpm: 0, beatTimes: [], cutTimes: [] },
    proVfx: "none",
    proVfxIntensity: 80,
    visualizer: { waveformEnabled: false, vinylEnabled: false, songTitle: "", artistName: "" },
    songBadge: { enabled: false, title: "", artist: "" },
    transformMode: false,
    selectedTransformTarget: null, // "lyric" | "visualizer" | "vinyl" | "song_badge" | null
    transformBoxes: {
      lyric: null,
      visualizer: null,
      vinyl: null,
      song_badge: null,
    },
    boxCustomized: {
      lyric: false,
      visualizer: false,
      vinyl: false,
      song_badge: false,
    },
    tapSlideMix: { active: false, stamps: [] },
    fullTrackCues: [], // Absolute audio-file timestamps for instant trim re-sync
    selectedLyricIdx: -1,
    aiConfig: { hasGeminiKey: false, hasOpenAIKey: false, defaultProvider: "gemini" },
    aiTranscribing: false,
    lyricsEnabled: false,
    multiLineLyric: false,
    textStylePreset: "clean_shadow",
    lyricsText: "",
    lyricCues: [], // [{ id, start, end, text, words }]
    lyricsAnimation: "karaoke_word_highlight",
    lyricsStyle: "modern_clean",
    lyricsPosition: "bottom_safe",
    lyricsSize: "medium",
    lyricsOffset: 0.0,
    lyricCustom: {
      fontFamily: "",
      fontItalic: false,
      fontScalePercent: 100,
      textColor: "",
      strokeEnabled: null,
      strokeColor: "",
      yPercent: null,
    },
    tapSync: {
      active: false,
      lines: [],
      stamped: [],
      cursor: 0,
    },
    activeSlideUid: null,
    activeJobId: null,
    pollTimer: null,
    progressEs: null,
    preview: {
      playing: false,
      time: 0,
      lastTs: 0,
      rafId: null,
    },
    dragSrcIndex: null,
  };

  const els = {
    summaryPill: document.getElementById("summaryPill"),
    slideCount: document.getElementById("slideCount"),
    outputCount: document.getElementById("outputCount"),
    btnImportWorkspace: document.getElementById("btnImportWorkspace"),
    btnAddImages: document.getElementById("btnAddImages"),
    btnClearSlides: document.getElementById("btnClearSlides"),
    fileInputImages: document.getElementById("fileInputImages"),
    dropZone: document.getElementById("dropZone"),
    slideList: document.getElementById("slideList"),

    tabPreview: document.getElementById("tabPreview"),
    tabOutput: document.getElementById("tabOutput"),
    viewPreview: document.getElementById("viewPreview"),
    viewOutput: document.getElementById("viewOutput"),
    previewCanvas: document.getElementById("previewCanvas"),
    blendOverlayCanvas: document.getElementById("blendOverlayCanvas"),
    previewEmpty: document.getElementById("previewEmpty"),
    btnPlayPause: document.getElementById("btnPlayPause"),
    timelineScrubber: document.getElementById("timelineScrubber"),
    timeDisplay: document.getElementById("timeDisplay"),
    btnQuickDownloadMp4: document.getElementById("btnQuickDownloadMp4"),
    activeSlideHint: document.getElementById("activeSlideHint"),
    settingsTabs: document.getElementById("settingsTabs"),
    trackSlidesRow: document.getElementById("trackSlidesRow"),
    trackLyricsRow: document.getElementById("trackLyricsRow"),
    trackAudioRow: document.getElementById("trackAudioRow"),

    activeVideoBox: document.getElementById("activeVideoBox"),
    outputVideoPlayer: document.getElementById("outputVideoPlayer"),
    activeVideoMeta: document.getElementById("activeVideoMeta"),
    btnDownloadActive: document.getElementById("btnDownloadActive"),
    outputEmpty: document.getElementById("outputEmpty"),
    outputList: document.getElementById("outputList"),

    timingModeToggle: document.getElementById("timingModeToggle"),
    autoDurationBox: document.getElementById("autoDurationBox"),
    totalDurationInput: document.getElementById("totalDurationInput"),
    durationPresets: document.getElementById("durationPresets"),
    beatBpmBadge: document.getElementById("beatBpmBadge"),
    beatDensitySelect: document.getElementById("beatDensitySelect"),
    btnSaveProject: document.getElementById("btnSaveProject"),
    btnLoadProject: document.getElementById("btnLoadProject"),
    fileInputProject: document.getElementById("fileInputProject"),
    visualizerWaveCheck: document.getElementById("visualizerWaveCheck"),
    visualizerVinylCheck: document.getElementById("visualizerVinylCheck"),
    vizSongInput: document.getElementById("vizSongInput"),
    vizArtistInput: document.getElementById("vizArtistInput"),
    proVfxSelect: document.getElementById("proVfxSelect"),
    proVfxBadge: document.getElementById("proVfxBadge"),
    proVfxIntensityWrap: document.getElementById("proVfxIntensityWrap"),
    proVfxIntensityRange: document.getElementById("proVfxIntensityRange"),
    proVfxIntensityValue: document.getElementById("proVfxIntensityValue"),
    btnAutoMixMusic: document.getElementById("btnAutoMixMusic"),
    autoMixEffectsCheck: document.getElementById("autoMixEffectsCheck"),
    btnTapMixSlides: document.getElementById("btnTapMixSlides"),
    btnResetEvenMix: document.getElementById("btnResetEvenMix"),
    tapMixSlidesBox: document.getElementById("tapMixSlidesBox"),
    tapMixSlidesHint: document.getElementById("tapMixSlidesHint"),
    btnStampSlideBeat: document.getElementById("btnStampSlideBeat"),
    autoMixStatus: document.getElementById("autoMixStatus"),
    defaultPhotoEffect: document.getElementById("defaultPhotoEffect"),
    defaultTransition: document.getElementById("defaultTransition"),
    btnApplyPhotoEffectAll: document.getElementById("btnApplyPhotoEffectAll"),
    btnApplyTransitionAll: document.getElementById("btnApplyTransitionAll"),
    transitionDurationInput: document.getElementById("transitionDurationInput"),
    transitionDurationValue: document.getElementById("transitionDurationValue"),
    aspectRatioSelect: document.getElementById("aspectRatioSelect"),
    activePresetBadge: document.getElementById("activePresetBadge"),
    quickPresetsGrid: document.getElementById("quickPresetsGrid"),
    quickPresetDesc: document.getElementById("quickPresetDesc"),
    layoutCategoryTabs: document.getElementById("layoutCategoryTabs"),
    layoutCardsGrid: document.getElementById("layoutCardsGrid"),
    layoutModeSelect: document.getElementById("layoutModeSelect"),
    activeLayoutBadge: document.getElementById("activeLayoutBadge"),
    layoutDesc: document.getElementById("layoutDesc"),
    filterCategoryTabs: document.getElementById("filterCategoryTabs"),
    colorFilterPills: document.getElementById("colorFilterPills"),
    colorFilterSelect: document.getElementById("colorFilterSelect"),
    activeFilterBadge: document.getElementById("activeFilterBadge"),
    filterIntensityRange: document.getElementById("filterIntensityRange"),
    filterIntensityValue: document.getElementById("filterIntensityValue"),
    particleCategoryTabs: document.getElementById("particleCategoryTabs"),
    particlePills: document.getElementById("particlePills"),
    particlesSelect: document.getElementById("particlesSelect"),
    activeParticleBadge: document.getElementById("activeParticleBadge"),
    fpsSelect: document.getElementById("fpsSelect"),
    introOutroSelect: document.getElementById("introOutroSelect"),
    introOutroDesc: document.getElementById("introOutroDesc"),
    themedFrameSelect: document.getElementById("themedFrameSelect"),
    activeThemedFrameBadge: document.getElementById("activeThemedFrameBadge"),
    blendOverlaySelect: document.getElementById("blendOverlaySelect"),
    activeBlendOverlayBadge: document.getElementById("activeBlendOverlayBadge"),
    blendOverlayOpacityRange: document.getElementById("blendOverlayOpacityRange"),
    blendOverlayOpacityValue: document.getElementById("blendOverlayOpacityValue"),

    audio1Card: document.getElementById("audio1Card"),
    audio2Card: document.getElementById("audio2Card"),
    lyricSourceAudio1: document.getElementById("lyricSourceAudio1"),
    lyricSourceAudio2: document.getElementById("lyricSourceAudio2"),
    btnAddAudio: document.getElementById("btnAddAudio"),
    btnClearAudio: document.getElementById("btnClearAudio"),
    btnMuteAudio1: document.getElementById("btnMuteAudio1"),
    audioName: document.getElementById("audioName"),
    audioUrlInput: document.getElementById("audioUrlInput"),
    btnExtractAudioUrl: document.getElementById("btnExtractAudioUrl"),
    audioUrlStatus: document.getElementById("audioUrlStatus"),
    audioPreviewPlayer: document.getElementById("audioPreviewPlayer"),
    audioTrimmerBox: document.getElementById("audioTrimmerBox"),
    trimDurationChip: document.getElementById("trimDurationChip"),
    waveformTrack: document.getElementById("waveformTrack"),
    audioWaveformCanvas: document.getElementById("audioWaveformCanvas"),
    trimWindow: document.getElementById("trimWindow"),
    trimPlayhead: document.getElementById("trimPlayhead"),
    audioDualRangeFill: document.getElementById("audioDualRangeFill"),
    audioStartRange: document.getElementById("audioStartRange"),
    audioEndRange: document.getElementById("audioEndRange"),
    trimStartDisplay: document.getElementById("trimStartDisplay"),
    trimEndDisplay: document.getElementById("trimEndDisplay"),
    trimDurationDisplay: document.getElementById("trimDurationDisplay"),
    selectedAudioDurText: document.getElementById("selectedAudioDurText"),
    selectedAudioDurBanner: document.getElementById("selectedAudioDurBanner"),
    audioStartSecInput: document.getElementById("audioStartSecInput"),
    audioEndSecInput: document.getElementById("audioEndSecInput"),
    audioStartMmSsInput: document.getElementById("audioStartMmSsInput"),
    audioEndMmSsInput: document.getElementById("audioEndMmSsInput"),
    audioVolumeRange: document.getElementById("audioVolumeRange"),
    audioVolumeValue: document.getElementById("audioVolumeValue"),
    btnPlayAudioSelection: document.getElementById("btnPlayAudioSelection"),
    audioLoopSelectionCheck: document.getElementById("audioLoopSelectionCheck"),
    fileInputAudio: document.getElementById("fileInputAudio"),

    btnAddAudio2: document.getElementById("btnAddAudio2"),
    btnClearAudio2: document.getElementById("btnClearAudio2"),
    btnMuteAudio2: document.getElementById("btnMuteAudio2"),
    audio2Name: document.getElementById("audio2Name"),
    audio2UrlInput: document.getElementById("audio2UrlInput"),
    btnExtractAudio2Url: document.getElementById("btnExtractAudio2Url"),
    audio2UrlStatus: document.getElementById("audio2UrlStatus"),
    audio2PreviewPlayer: document.getElementById("audio2PreviewPlayer"),
    audio2TrimmerBox: document.getElementById("audio2TrimmerBox"),
    trimDurationChip2: document.getElementById("trimDurationChip2"),
    waveformTrack2: document.getElementById("waveformTrack2"),
    audio2WaveformCanvas: document.getElementById("audio2WaveformCanvas"),
    trimWindow2: document.getElementById("trimWindow2"),
    trimPlayhead2: document.getElementById("trimPlayhead2"),
    audio2DualRangeFill: document.getElementById("audio2DualRangeFill"),
    audio2StartRange: document.getElementById("audio2StartRange"),
    audio2EndRange: document.getElementById("audio2EndRange"),
    trimStartDisplay2: document.getElementById("trimStartDisplay2"),
    trimEndDisplay2: document.getElementById("trimEndDisplay2"),
    trimDurationDisplay2: document.getElementById("trimDurationDisplay2"),
    selectedAudio2DurText: document.getElementById("selectedAudio2DurText"),
    selectedAudio2DurBanner: document.getElementById("selectedAudio2DurBanner"),
    audio2StartSecInput: document.getElementById("audio2StartSecInput"),
    audio2EndSecInput: document.getElementById("audio2EndSecInput"),
    audio2StartMmSsInput: document.getElementById("audio2StartMmSsInput"),
    audio2EndMmSsInput: document.getElementById("audio2EndMmSsInput"),
    audio2VolumeRange: document.getElementById("audio2VolumeRange"),
    audio2VolumeValue: document.getElementById("audio2VolumeValue"),
    btnPlayAudio2Selection: document.getElementById("btnPlayAudio2Selection"),
    audio2LoopSelectionCheck: document.getElementById("audio2LoopSelectionCheck"),
    fileInputAudio2: document.getElementById("fileInputAudio2"),

    videoVolumeRange: document.getElementById("videoVolumeRange"),
    videoVolumeValue: document.getElementById("videoVolumeValue"),
    autoSyncDurationCheck: document.getElementById("autoSyncDurationCheck"),
    autoSyncDurationBadge: document.getElementById("autoSyncDurationBadge"),
    autoSyncBadgeVal: document.getElementById("autoSyncBadgeVal"),
    audioFadeCheck: document.getElementById("audioFadeCheck"),
    autoTranscribeAudioCheck: document.getElementById("autoTranscribeAudioCheck"),

    previewTransformLayer: document.getElementById("previewTransformLayer"),
    snapGuideV: document.getElementById("snapGuideV"),
    snapGuideH: document.getElementById("snapGuideH"),
    activeTransformBox: document.getElementById("activeTransformBox"),
    transformBoxBadge: document.getElementById("transformBoxBadge"),
    btnToggleTransformMode: document.getElementById("btnToggleTransformMode"),
    transformTargetPills: document.getElementById("transformTargetPills"),
    btnResetTransformBoxes: document.getElementById("btnResetTransformBoxes"),

    btnUploadLyrics: document.getElementById("btnUploadLyrics"),
    lyricsEnabledCheck: document.getElementById("lyricsEnabledCheck"),
    btnAiTranscribe: document.getElementById("btnAiTranscribe"),
    btnForceReTranscribe: document.getElementById("btnForceReTranscribe"),
    transcribeSelectionOnlyCheck: document.getElementById("transcribeSelectionOnlyCheck"),
    btnToggleAiConfig: document.getElementById("btnToggleAiConfig"),
    aiLyricStatus: document.getElementById("aiLyricStatus"),
    aiConfigBox: document.getElementById("aiConfigBox"),
    aiKeyStatusBadge: document.getElementById("aiKeyStatusBadge"),
    aiProviderSelect: document.getElementById("aiProviderSelect"),
    aiLanguageSelect: document.getElementById("aiLanguageSelect"),
    aiApiKeyInput: document.getElementById("aiApiKeyInput"),
    btnSaveAiKey: document.getElementById("btnSaveAiKey"),
    lyricsTextInput: document.getElementById("lyricsTextInput"),
    fileInputLyrics: document.getElementById("fileInputLyrics"),
    btnAutoDistributeLyrics: document.getElementById("btnAutoDistributeLyrics"),
    btnToggleTapSync: document.getElementById("btnToggleTapSync"),
    tapSyncBox: document.getElementById("tapSyncBox"),
    tapSyncHint: document.getElementById("tapSyncHint"),
    btnTapStamp: document.getElementById("btnTapStamp"),
    quickLyricEditorWrap: document.getElementById("quickLyricEditorWrap"),
    quickLyricEditorList: document.getElementById("quickLyricEditorList"),
    btnAddLyricCue: document.getElementById("btnAddLyricCue"),
    lyricAnimationSelect: document.getElementById("lyricAnimationSelect"),
    lyricDisplayModeToggle: document.getElementById("lyricDisplayModeToggle"),
    textStylePresetSelect: document.getElementById("textStylePresetSelect"),
    songBadgeEnabledCheck: document.getElementById("songBadgeEnabledCheck"),
    songBadgeTitleInput: document.getElementById("songBadgeTitleInput"),
    songBadgeArtistInput: document.getElementById("songBadgeArtistInput"),
    kineticPresetChips: document.getElementById("kineticPresetChips"),
    lyricDomOverlay: document.getElementById("lyricDomOverlay"),
    lyricAnimDesc: document.getElementById("lyricAnimDesc"),
    lyricStyleSelect: document.getElementById("lyricStyleSelect"),
    lyricPositionSelect: document.getElementById("lyricPositionSelect"),
    lyricSizeSelect: document.getElementById("lyricSizeSelect"),
    lyricOffsetInput: document.getElementById("lyricOffsetInput"),
    btnResetLyricCustom: document.getElementById("btnResetLyricCustom"),
    lyricFontSelect: document.getElementById("lyricFontSelect"),
    lyricFontItalicCheck: document.getElementById("lyricFontItalicCheck"),
    lyricFontScaleRange: document.getElementById("lyricFontScaleRange"),
    lyricFontScaleVal: document.getElementById("lyricFontScaleVal"),
    lyricTextColorInput: document.getElementById("lyricTextColorInput"),
    lyricTextColorHex: document.getElementById("lyricTextColorHex"),
    lyricStrokeColorInput: document.getElementById("lyricStrokeColorInput"),
    lyricStrokeEnabledCheck: document.getElementById("lyricStrokeEnabledCheck"),
    lyricYPercentRange: document.getElementById("lyricYPercentRange"),
    lyricYPercentVal: document.getElementById("lyricYPercentVal"),
    zoneBtns: document.querySelectorAll(".zone-btn"),

    outputNameInput: document.getElementById("outputNameInput"),
    smartAutoMoodSelect: document.getElementById("smartAutoMoodSelect"),
    btnAutoStyleCombo: document.getElementById("btnAutoStyleCombo"),
    autoComboStatus: document.getElementById("autoComboStatus"),
    batchRatioChecks: document.querySelectorAll(".batch-ratio-check"),

    progressBox: document.getElementById("progressBox"),
    progressText: document.getElementById("progressText"),
    progressEta: document.getElementById("progressEta"),
    progressFill: document.getElementById("progressFill"),
    errorBanner: document.getElementById("errorBanner"),
    encoderBadge: document.getElementById("encoderBadge"),
    btnRender: document.getElementById("btnRender"),
    btnCancelRender: document.getElementById("btnCancelRender"),
  };

  const ctx = els.previewCanvas.getContext("2d");

  function uid() {
    return Math.random().toString(36).slice(2, 10);
  }

  function formatTime(sec) {
    const s = Math.max(0, sec);
    const m = Math.floor(s / 60);
    const rem = (s % 60).toFixed(1).padStart(4, "0");
    return `${String(m).padStart(2, "0")}:${rem}`;
  }

  function formatMmSsMs(sec) {
    const s = Math.max(0, Number(sec) || 0);
    const m = Math.floor(s / 60);
    const rem = (s % 60).toFixed(3).padStart(6, "0");
    return `${String(m).padStart(2, "0")}:${rem}`;
  }

  function parseTimeInputToSec(raw) {
    const txt = String(raw || "").trim();
    if (!txt) return NaN;
    if (txt.includes(":")) {
      const parts = txt.split(":").map((p) => Number(p.trim()));
      if (parts.some((p) => !Number.isFinite(p) || p < 0)) return NaN;
      if (parts.length === 2) return parts[0] * 60 + parts[1];
      if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
      return NaN;
    }
    const num = Number(txt.replace(",", "."));
    return Number.isFinite(num) && num >= 0 ? num : NaN;
  }

  function formatBytes(bytes) {
    if (!bytes) return "0 B";
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function showError(msg) {
    if (!msg) {
      els.errorBanner.classList.add("hidden");
      els.errorBanner.textContent = "";
    } else {
      els.errorBanner.textContent = msg;
      els.errorBanner.classList.remove("hidden");
    }
  }

  function resolveMotionIdClient(rawId, slideIndex) {
    const list = (state.meta && state.meta.kenBurnsMotions) || [];
    const item = list.find((m) => m.id === rawId);
    if (item && item.config && item.config.type === "sequence") {
      const pool = item.config.pool || ["zoom_in_slow"];
      return pool[slideIndex % pool.length];
    }
    return rawId || "zoom_in_slow";
  }

  const CLIENT_TRANSITION_ALIASES = {
    none: "cut_none",
    crossfade: "cross_dissolve",
    whip_left: "slide_left",
    whip_right: "slide_right",
    slide_up: "push_up",
    slide_down: "push_up",
    zoom_in: "zoom_through_in",
    zoom_out: "zoom_through_out",
    flash: "flash_white",
    spin: "blur_dissolve",
    smooth_left: "xfade_smooth_left",
    smooth_right: "xfade_smooth_right",
    smooth_up: "xfade_smooth_up",
    horz_open: "xfade_horz_open",
    vert_open: "xfade_vert_open",
    pixelize: "xfade_pixelize",
    radial: "xfade_radial",
    circle_open: "xfade_circle_open",
    diag_tl: "xfade_diag_tl",
    dissolve: "xfade_dissolve",
  };

  function resolveTransitionIdClient(rawId, boundaryIndex) {
    const tid = CLIENT_TRANSITION_ALIASES[rawId] || rawId;
    const list = (state.meta && state.meta.transitionConfigs) || [];
    const item = list.find((t) => t.id === tid);
    if (item && item.config && item.config.type === "sequence") {
      const pool = item.config.pool || ["cross_dissolve"];
      if (item.config.noRepeat && pool.length > 1) {
        let lastIdx = -1;
        let pickIdx = 0;
        for (let k = 0; k <= boundaryIndex; k++) {
          pickIdx = (k * 5 + 3) % pool.length;
          if (pickIdx === lastIdx) pickIdx = (pickIdx + 1) % pool.length;
          lastIdx = pickIdx;
        }
        return pool[pickIdx];
      }
      return pool[boundaryIndex % pool.length];
    }
    return tid || "cross_dissolve";
  }

  function isCutTransitionClient(tid) {
    const list = (state.meta && state.meta.transitionConfigs) || [];
    const item = list.find((t) => t.id === tid);
    return tid === "cut_none" || tid === "none" || (item && item.config && item.config.type === "cut");
  }

  function computePreviewTimeline() {
    const n = state.slides.length;
    if (n === 0) return { segments: [], totalDuration: 0 };

    const transNom = Math.max(0, Number(state.transitionDuration) || 0.6);
    const transitions = state.slides.map((s, i) => {
      if (i === n - 1) return "cut_none";
      const raw = s.transitionAfter === "default" ? state.defaultTransition : s.transitionAfter;
      return resolveTransitionIdClient(raw, i);
    });

    let clipDurs = [];
    let overlaps = [];

    if (state.timingMode === "auto") {
      const totalDur = Math.max(n * 0.27, Number(state.totalDuration) || 30);
      const maxSafeTrans = n > 1 ? Math.max(0, (totalDur / n) * 0.45) : 0;
      const effTrans = n > 1 ? Math.min(transNom, maxSafeTrans) : 0;
      overlaps = transitions.slice(0, n - 1).map((tr) => (isCutTransitionClient(tr) ? 0 : effTrans));
      const sumOver = overlaps.reduce((a, b) => a + b, 0);
      const perSlide = (totalDur + sumOver) / n;
      clipDurs = new Array(n).fill(perSlide);
    } else {
      clipDurs = state.slides.map((s) => Math.max(0.5, Number(s.duration) || 4.0));
      overlaps = [];
      for (let i = 0; i < n - 1; i++) {
        if (isCutTransitionClient(transitions[i])) overlaps.push(0);
        else overlaps.push(Math.min(transNom, clipDurs[i] / 3, clipDurs[i + 1] / 3));
      }
    }

    const segments = [];
    let cursor = 0;
    for (let i = 0; i < n; i++) {
      const ov = i < n - 1 ? overlaps[i] : 0;
      segments.push({
        index: i,
        slide: state.slides[i],
        motionId: resolveMotionIdClient(state.slides[i].photoEffect, i),
        start: cursor,
        duration: clipDurs[i],
        end: cursor + clipDurs[i],
        overlapAfter: ov,
        transitionAfter: transitions[i],
      });
      if (i < n - 1) cursor += clipDurs[i] - ov;
    }

    const totalDuration = segments[n - 1].end;
    return { segments, totalDuration };
  }

  function updateSummary() {
    const tl = computePreviewTimeline();
    const n = state.slides.length;
    els.slideCount.textContent = String(n);
    if (n === 0) {
      els.summaryPill.textContent = "0 media • 0.0s";
    } else {
      const avg = (tl.totalDuration / n).toFixed(1);
      els.summaryPill.textContent = `${n} media • ~${avg}s/mục • Tổng ${tl.totalDuration.toFixed(1)}s`;
    }
    els.previewEmpty.classList.toggle("hidden", n > 0);
    updateTimeReadout(tl);
  }

  function updateTimeReadout(tl = computePreviewTimeline()) {
    const total = tl.totalDuration;
    if (state.preview.time > total) state.preview.time = 0;
    els.timeDisplay.textContent = `${formatTime(state.preview.time)} / ${formatTime(total)}`;
    const pct = total > 0 ? Math.round((state.preview.time / total) * 1000) : 0;
    els.timelineScrubber.value = String(pct);
  }

  function buildOptionList(items, selected, includeDefault = false) {
    let html = includeDefault ? `<option value="default" ${selected === "default" ? "selected" : ""}>Theo cài đặt chung</option>` : "";
    for (const it of items) {
      html += `<option value="${it.id}" ${selected === it.id ? "selected" : ""}>${it.label}</option>`;
    }
    return html;
  }

  function renderSlideList() {
    els.slideList.innerHTML = "";
    const tl = computePreviewTimeline();

    state.slides.forEach((slide, idx) => {
      const card = document.createElement("div");
      card.className = "slide-card" + (slide.uid === state.activeSlideUid ? " active" : "");
      card.draggable = true;
      card.dataset.index = String(idx);

      const segDur = tl.segments[idx] ? tl.segments[idx].duration.toFixed(1) : slide.duration.toFixed(1);
      const isLast = idx === state.slides.length - 1;
      const isVid = slide.mediaType === "video";
      card.className = "slide-card" + (isVid ? " is-video" : "") + (slide.uid === state.activeSlideUid ? " active" : "");

      card.innerHTML = `
        <div class="slide-top">
          <div class="slide-thumb-wrap">
            <img class="slide-thumb" src="${slide.thumbUrl}" alt="" />
            ${isVid && slide.origDuration ? `<span class="media-dur-badge">🎬 ${slide.origDuration.toFixed(1)}s</span>` : ""}
          </div>
          <div class="slide-head-row">
            <div class="slide-info">
              <div class="slide-title">#${idx + 1} ${isVid ? "🎬" : "🖼️"} ${slide.name}</div>
              <div class="slide-sub">${slide.width}×${slide.height} • ~${segDur}s</div>
            </div>
            <div class="slide-actions">
              <button type="button" class="icon-btn btn-up" title="Lên">↑</button>
              <button type="button" class="icon-btn btn-down" title="Xuống">↓</button>
              <button type="button" class="icon-btn del btn-del" title="Xóa">✕</button>
            </div>
          </div>
        </div>
        ${isVid ? `
        <div class="clip-trim-row">
          <div class="mini-field">
            <label>Cắt đầu (s)</label>
            <input type="number" class="inp-trim-start" min="0" max="${Math.max(0, (slide.origDuration || 60) - 0.5).toFixed(1)}" step="0.2" value="${Number(slide.trimStart || 0).toFixed(1)}" />
          </div>
          <div class="mini-field">
            <label>Cắt cuối (s)</label>
            <input type="number" class="inp-trim-end" min="0.5" max="${Math.max(0.5, slide.origDuration || 60).toFixed(1)}" step="0.2" value="${Number(slide.trimEnd != null ? slide.trimEnd : (slide.origDuration || 8)).toFixed(1)}" />
          </div>
          <button type="button" class="btn-clip-audio ${slide.keepAudio ? "" : "muted"}" title="Bật/tắt âm thanh gốc của clip">${slide.keepAudio ? "🔊" : "🔇"}</button>
        </div>` : ""}
        <div class="slide-controls">
          <div class="mini-field">
            <label>Hiệu ứng</label>
            <select class="sel-photo-eff">${buildOptionList(state.meta.photoEffects, slide.photoEffect)}</select>
          </div>
          <div class="mini-field">
            <label>${state.timingMode === "per_slide" ? "Thời lượng (s)" : "Tự chia"}</label>
            <input type="number" class="inp-slide-dur" min="0.5" max="120" step="0.5" value="${slide.duration}" ${state.timingMode === "auto" ? "disabled" : ""} />
          </div>
          ${!isLast ? `
          <div class="mini-field full">
            <label>Chuyển cảnh</label>
            <select class="sel-trans">${buildOptionList(state.meta.transitions, slide.transitionAfter, true)}</select>
          </div>` : ""}
        </div>
      `;

      card.addEventListener("click", (e) => {
        if (e.target.closest("select, input, button")) return;
        state.activeSlideUid = slide.uid;
        if (tl.segments[idx]) {
          state.preview.time = tl.segments[idx].start;
          syncAudioToPreview(state.preview.playing);
          drawPreviewFrame();
        }
        renderSlideList();
      });

      card.querySelector(".btn-up").addEventListener("click", () => moveSlide(idx, -1));
      card.querySelector(".btn-down").addEventListener("click", () => moveSlide(idx, 1));
      card.querySelector(".btn-del").addEventListener("click", () => removeSlide(idx));

      if (isVid) {
        const inpTs = card.querySelector(".inp-trim-start");
        const inpTe = card.querySelector(".inp-trim-end");
        const btnAud = card.querySelector(".btn-clip-audio");
        const maxD = slide.origDuration || 60;
        inpTs.addEventListener("change", () => {
          slide.trimStart = Math.max(0, Math.min(maxD - 0.5, Number(inpTs.value) || 0));
          if (slide.trimEnd <= slide.trimStart + 0.3) {
            slide.trimEnd = Math.min(maxD, slide.trimStart + 1.0);
            inpTe.value = slide.trimEnd.toFixed(1);
          }
          slide.duration = Number((slide.trimEnd - slide.trimStart).toFixed(2));
          updateSummary();
          renderSlideList();
          drawPreviewFrame();
        });
        inpTe.addEventListener("change", () => {
          slide.trimEnd = Math.max(slide.trimStart + 0.4, Math.min(maxD, Number(inpTe.value) || maxD));
          inpTe.value = slide.trimEnd.toFixed(1);
          slide.duration = Number((slide.trimEnd - slide.trimStart).toFixed(2));
          updateSummary();
          renderSlideList();
          drawPreviewFrame();
        });
        btnAud.addEventListener("click", () => {
          slide.keepAudio = !slide.keepAudio;
          btnAud.classList.toggle("muted", !slide.keepAudio);
          btnAud.textContent = slide.keepAudio ? "🔊" : "🔇";
          syncAudioToPreview(state.preview.playing);
        });
      }

      card.querySelector(".sel-photo-eff").addEventListener("change", (e) => {
        slide.photoEffect = e.target.value;
        drawPreviewFrame();
      });

      card.querySelector(".inp-slide-dur").addEventListener("input", (e) => {
        slide.duration = Math.max(0.5, Number(e.target.value) || 4.0);
        updateSummary();
        drawPreviewFrame();
      });

      const selTrans = card.querySelector(".sel-trans");
      if (selTrans) {
        selTrans.addEventListener("change", (e) => {
          slide.transitionAfter = e.target.value;
          updateSummary();
          drawPreviewFrame();
        });
      }

      card.addEventListener("dragstart", () => {
        state.dragSrcIndex = idx;
        card.classList.add("dragging");
      });
      card.addEventListener("dragend", () => {
        card.classList.remove("dragging");
        state.dragSrcIndex = null;
      });
      card.addEventListener("dragover", (e) => e.preventDefault());
      card.addEventListener("drop", (e) => {
        e.preventDefault();
        if (state.dragSrcIndex === null || state.dragSrcIndex === idx) return;
        const [moved] = state.slides.splice(state.dragSrcIndex, 1);
        state.slides.splice(idx, 0, moved);
        renderSlideList();
        updateSummary();
        drawPreviewFrame();
      });

      els.slideList.appendChild(card);
    });
  }

  function moveSlide(idx, delta) {
    const target = idx + delta;
    if (target < 0 || target >= state.slides.length) return;
    const [item] = state.slides.splice(idx, 1);
    state.slides.splice(target, 0, item);
    renderSlideList();
    updateSummary();
    drawPreviewFrame();
  }

  function removeSlide(idx) {
    const [removed] = state.slides.splice(idx, 1);
    if (removed && removed.videoEl) {
      removed.videoEl.pause();
      removed.videoEl.removeAttribute("src");
    }
    renderSlideList();
    updateSummary();
    drawPreviewFrame();
  }

  function addSlideFromMeta(meta) {
    const mediaType = meta.mediaType || "image";
    const imgEl = new Image();
    imgEl.src = mediaType === "video" ? meta.thumbUrl : meta.url;
    imgEl.onload = () => drawPreviewFrame();

    let videoEl = null;
    if (mediaType === "video") {
      videoEl = document.createElement("video");
      videoEl.src = meta.url;
      videoEl.preload = "auto";
      videoEl.playsInline = true;
      videoEl.onloadeddata = () => drawPreviewFrame();
    }

    const origDur = meta.duration ? Number(meta.duration) : null;
    const defaultDur = mediaType === "video" && origDur
      ? Number(Math.min(15, Math.max(0.8, origDur)).toFixed(2))
      : 4.0;

    state.slides.push({
      uid: uid(),
      imageId: meta.id,
      name: meta.name,
      mediaType,
      width: meta.width,
      height: meta.height,
      origDuration: origDur,
      hasAudio: Boolean(meta.hasAudio),
      trimStart: 0,
      trimEnd: mediaType === "video" ? (origDur || defaultDur) : null,
      keepAudio: true,
      url: meta.url,
      thumbUrl: meta.thumbUrl,
      photoEffect: mediaType === "video" ? "none" : state.defaultPhotoEffect,
      transitionAfter: "default",
      duration: defaultDur,
      imgEl,
      videoEl,
    });
  }

  async function uploadImageFiles(fileList) {
    showError("");
    const files = Array.from(fileList).filter((f) =>
      f.type.startsWith("image/") ||
      f.type.startsWith("video/") ||
      /\.(jpg|jpeg|png|webp|bmp|mp4|mov|webm|mkv|m4v)$/i.test(f.name)
    );
    if (!files.length) return;

    for (const file of files) {
      const res = await fetch("/api/upload-media", {
        method: "POST",
        headers: { "X-Filename": encodeURIComponent(file.name) },
        body: file,
      });
      const data = await res.json();
      if (!res.ok) {
        showError(data.error || "Không tải được ảnh.");
        continue;
      }
      addSlideFromMeta(data);
    }
    renderSlideList();
    updateSummary();
    drawPreviewFrame();
  }

  async function importWorkspaceImages() {
    showError("");
    els.btnImportWorkspace.disabled = true;
    try {
      const res = await fetch("/api/import-workspace", { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Lỗi nạp ảnh.");
      if (!data.images.length) {
        showError("Không tìm thấy ảnh nào trong thư mục E:\\video.");
        return;
      }
      for (const meta of data.images) {
        addSlideFromMeta(meta);
      }
      renderSlideList();
      updateSummary();
      drawPreviewFrame();
    } catch (err) {
      showError(err.message);
    } finally {
      els.btnImportWorkspace.disabled = false;
    }
  }

  // ---- Real-time HTML5 Canvas Preview ----
  function getTargetVideoDims() {
    const ars = (state.meta && state.meta.aspectRatios) || [];
    const found = ars.find((a) => a.id === state.aspectRatio);
    return found ? [found.width, found.height] : [1080, 1920];
  }

  function syncCanvasSize() {
    const [vw, vh] = getTargetVideoDims();
    const s = Math.min(600 / vw, 600 / vh);
    const w = Math.max(120, Math.round(vw * s));
    const h = Math.max(120, Math.round(vh * s));
    if (els.previewCanvas.width !== w || els.previewCanvas.height !== h) {
      els.previewCanvas.width = w;
      els.previewCanvas.height = h;
    }
    if (els.blendOverlayCanvas) {
      if (els.blendOverlayCanvas.width !== w || els.blendOverlayCanvas.height !== h) {
        els.blendOverlayCanvas.width = w;
        els.blendOverlayCanvas.height = h;
      }
      els.blendOverlayCanvas.style.left = `${els.previewCanvas.offsetLeft}px`;
      els.blendOverlayCanvas.style.top = `${els.previewCanvas.offsetTop}px`;
      els.blendOverlayCanvas.style.width = `${els.previewCanvas.offsetWidth || w}px`;
      els.blendOverlayCanvas.style.height = `${els.previewCanvas.offsetHeight || h}px`;
    }
  }

  function scaleCssFilter(cssStr, intensityPct) {
    const k = Math.max(0, Math.min(1, Number(intensityPct) / 100));
    if (!cssStr || cssStr === "none" || k <= 0) return "none";
    if (k >= 0.999) return cssStr;
    return cssStr.replace(/([a-z-]+)\(([-+]?\d*\.?\d+)(deg)?\)/gi, (_, fn, numStr, unit) => {
      const val = Number(numStr);
      const low = fn.toLowerCase();
      if (low === "brightness" || low === "contrast" || low === "saturate") {
        return `${low}(${(1 + (val - 1) * k).toFixed(3)})`;
      }
      if (low === "sepia" || low === "grayscale") {
        return `${low}(${(val * k).toFixed(3)})`;
      }
      if (low === "hue-rotate") {
        return `hue-rotate(${(val * k).toFixed(2)}${unit || "deg"})`;
      }
      return `${fn}(${numStr}${unit || ""})`;
    });
  }

  function cssFilterString() {
    const list = (state.meta && state.meta.colorFilters) || [];
    const flt = list.find((f) => f.id === state.colorFilter);
    if (!flt) return "none";
    return scaleCssFilter(flt.cssFilter, state.filterIntensity);
  }

  function evalEasing(t, name = "linear") {
    const c = Math.max(0, Math.min(1, t));
    if (name === "easeInOutSine") return -(Math.cos(Math.PI * c) - 1) / 2;
    if (name === "easeOutQuad") return 1 - (1 - c) ** 2;
    if (name === "easeInOutQuad") return c < 0.5 ? 2 * c * c : 1 - ((-2 * c + 2) ** 2) / 2;
    if (name === "easeOutCubic") return 1 - (1 - c) ** 3;
    if (name === "easeInOutCubic") return c < 0.5 ? 4 * (c ** 3) : 1 - ((-2 * c + 2) ** 3) / 2;
    if (name === "easeInOutExpo") {
      if (c <= 0) return 0;
      if (c >= 1) return 1;
      return c < 0.5 ? (2 ** (20 * c - 10)) / 2 : (2 - (2 ** (-20 * c + 10))) / 2;
    }
    return c;
  }

  function effectTransform(motionId, t, localSec = 0) {
    const list = (state.meta && state.meta.kenBurnsMotions) || [];
    const item = list.find((m) => m.id === motionId);
    if (!item || !item.config || item.config.type === "none") {
      return { z: 1, ang: 0, px: 0, py: 0 };
    }
    const cfg = item.config;
    const e = evalEasing(t, cfg.easing || "linear");
    const z0 = cfg.startScale != null ? cfg.startScale : 1;
    const z1 = cfg.endScale != null ? cfg.endScale : 1;
    const x0 = cfg.startX != null ? cfg.startX : 0;
    const x1 = cfg.endX != null ? cfg.endX : 0;
    const y0 = cfg.startY != null ? cfg.startY : 0;
    const y1 = cfg.endY != null ? cfg.endY : 0;
    const r0 = cfg.startRotateDeg != null ? cfg.startRotateDeg : 0;
    const r1 = cfg.endRotateDeg != null ? cfg.endRotateDeg : 0;
    const pulseAmp = cfg.pulseAmp != null ? Number(cfg.pulseAmp) : 0;
    const pulseHz = cfg.pulseHz != null ? Number(cfg.pulseHz) : 2.0;
    const swayAmp = cfg.swayAmp != null ? Number(cfg.swayAmp) : 0;
    let zVal = z0 + (z1 - z0) * e;
    if (pulseAmp > 0) {
      zVal += pulseAmp * Math.exp(-(((Math.max(0, localSec) * pulseHz) % 1.0) * 5.0));
    }
    let rVal = r0 + (r1 - r0) * e;
    if (swayAmp > 0) {
      rVal += 0.65 * swayAmp * Math.sin(Math.max(0, localSec) * 2.4);
    }
    return {
      z: zVal,
      ang: (rVal * Math.PI) / 180,
      px: x0 + (x1 - x0) * e,
      py: y0 + (y1 - y0) * e,
    };
  }

  function getActiveLayoutConfig() {
    const list = (state.meta && state.meta.imageLayouts) || [];
    return list.find((l) => l.id === state.layoutMode) || list[0] || {
      id: "blur_bg_rounded",
      config: {
        background: { type: "blur_image", blurRadius: 35, brightness: 0.75, scale: 1.2 },
        foreground: { fit: "contain", scale: 0.88, borderRadius: 24, shadow: "0 12px 30px rgba(0,0,0,0.45)" },
      },
    };
  }

  function getMediaDrawSource(slide) {
    if (!slide) return null;
    if (slide.mediaType === "video" && slide.videoEl && slide.videoEl.readyState >= 2 && slide.videoEl.videoWidth > 0) {
      return { el: slide.videoEl, w: slide.videoEl.videoWidth, h: slide.videoEl.videoHeight };
    }
    const img = slide.imgEl;
    if (img && img.complete && img.naturalWidth > 0) {
      return { el: img, w: img.naturalWidth, h: img.naturalHeight };
    }
    return null;
  }

  function drawCoverImageInRect(targetCtx, mediaSrc, rx, ry, rw, rh, zoom, ang, px, py) {
    const srcEl = mediaSrc.el || mediaSrc;
    const sw = mediaSrc.w || mediaSrc.naturalWidth || mediaSrc.videoWidth || 1;
    const sh = mediaSrc.h || mediaSrc.naturalHeight || mediaSrc.videoHeight || 1;
    targetCtx.save();
    targetCtx.beginPath();
    targetCtx.rect(rx, ry, rw, rh);
    targetCtx.clip();

    const absA = Math.abs(ang);
    const cosA = Math.cos(absA);
    const sinA = Math.sin(absA);
    const rotReqW = rw * cosA + rh * sinA;
    const rotReqH = rw * sinA + rh * cosA;
    const minRotScale = Math.max(rotReqW / sw, rotReqH / sh);
    const baseScale = Math.max(rw / sw, rh / sh) * zoom;
    const finalScale = Math.max(baseScale, minRotScale);

    const dw = sw * finalScale;
    const dh = sh * finalScale;
    const maxDx = Math.max(0, (dw - rotReqW) / 2);
    const maxDy = Math.max(0, (dh - rotReqH) / 2);
    const dx = Math.max(-maxDx, Math.min(maxDx, px * rw));
    const dy = Math.max(-maxDy, Math.min(maxDy, py * rh));

    targetCtx.translate(rx + rw / 2 + dx, ry + rh / 2 + dy);
    targetCtx.rotate(ang);
    targetCtx.drawImage(srcEl, -dw / 2, -dh / 2, dw, dh);
    targetCtx.restore();
  }

  function drawLayoutOverlay(targetCtx, ovCfg, w, h) {
    if (!ovCfg) return;
    if (ovCfg.type === "letterbox_bars") {
      const bh = Math.max(2, Math.round(h * ((ovCfg.barHeightPercent || 12) / 100)));
      targetCtx.save();
      targetCtx.filter = "none";
      targetCtx.fillStyle = ovCfg.color || "#000000";
      targetCtx.fillRect(0, 0, w, bh);
      targetCtx.fillRect(0, h - bh, w, bh);
      targetCtx.restore();
    } else if (ovCfg.type === "film_sprockets") {
      const stripW = Math.max(5, Math.round(Math.min(w, h) * 0.068));
      const holeW = Math.max(3, Math.round(stripW * 0.56));
      const holeH = Math.max(4, Math.round(holeW * 1.35));
      const step = Math.max(holeH + 4, Math.round(holeH * 1.9));
      const hxL = Math.round((stripW - holeW) / 2);
      const hxR = Math.round(w - stripW + (stripW - holeW) / 2);
      targetCtx.save();
      targetCtx.filter = "none";
      targetCtx.fillStyle = ovCfg.holeColor || "#EAEAEA";
      let y = Math.max(2, Math.round((h % step) / 2));
      while (y + holeH <= h - 2) {
        targetCtx.fillRect(hxL, y, holeW, holeH);
        targetCtx.fillRect(hxR, y, holeW, holeH);
        y += step;
      }
      targetCtx.restore();
    }
  }

  function parseBorderCss(borderStr, scaleS) {
    if (!borderStr) return null;
    const mw = /(\d+(?:\.\d+)?)px/.exec(borderStr);
    const width = Math.max(1, (mw ? Number(mw[1]) : 1.5) * scaleS);
    const mc = /(rgba?\([^)]+\)|#[0-9a-fA-F]{6})/.exec(borderStr);
    return { width, color: mc ? mc[1] : "rgba(255,255,255,0.85)" };
  }

  function drawSlideToContext(targetCtx, seg, localSec, w, h, extraZoom = 0, extraAngleDeg = 0) {
    const lcfg = getActiveLayoutConfig().config || {};
    const isCoverArt = lcfg.layoutMode === "cover_art";
    const activeSlide = isCoverArt && state.slides.length ? state.slides[0] : seg.slide;
    const media = getMediaDrawSource(activeSlide);
    if (!media) return;

    const t = Math.max(0, Math.min(1, localSec / Math.max(0.01, seg.duration)));
    const tr = effectTransform(seg.motionId || activeSlide.photoEffect, t, localSec);
    const zoom = tr.z + extraZoom;
    const ang = tr.ang + (extraAngleDeg * Math.PI) / 180;
    const cf = cssFilterString();

    const [vw, vh] = getTargetVideoDims();
    const scaleS = Math.min(w, h) / Math.min(vw, vh);

    // 1. Multi-image collage layouts
    if (lcfg.layoutMode === "multi_image") {
      targetCtx.save();
      targetCtx.fillStyle = (lcfg.background && lcfg.background.color) || "#000000";
      targetCtx.fillRect(0, 0, w, h);
      targetCtx.filter = cf;
      const g = Math.max(2, Math.round((lcfg.gap || 8) * scaleS));
      let slots = [];
      if (lcfg.pattern === "1_top_2_bottom" || lcfg.slots === 3) {
        const topH = Math.round((h - g) * 0.60);
        const botH = h - g - topH;
        const w1 = Math.floor((w - g) / 2);
        const w2 = w - g - w1;
        slots = [[0, 0, w, topH], [0, topH + g, w1, botH], [w1 + g, topH + g, w2, botH]];
      } else if (lcfg.direction === "horizontal") {
        const w1 = Math.floor((w - g) / 2);
        const w2 = w - g - w1;
        slots = [[0, 0, w1, h], [w1 + g, 0, w2, h]];
      } else {
        const h1 = Math.floor((h - g) / 2);
        const h2 = h - g - h1;
        slots = [[0, 0, w, h1], [0, h1 + g, w, h2]];
      }
      const nSlides = state.slides.length;
      slots.forEach(([sx, sy, sw, sh], idx) => {
        const sl = state.slides[(seg.index + idx) % nSlides];
        const sMedia = getMediaDrawSource(sl);
        if (sMedia) {
          const sPx = idx % 2 === 0 ? tr.px : -tr.px;
          const sPy = idx % 2 === 0 ? tr.py : -tr.py;
          drawCoverImageInRect(targetCtx, sMedia, sx, sy, sw, sh, zoom, ang, sPx, sPy);
        }
      });
      targetCtx.restore();
      return;
    }

    const bgCfg = lcfg.background || {};
    const fgCfg = lcfg.foreground || {};
    const ovCfg = lcfg.overlay || null;

    targetCtx.save();

    // 2. Single-media cover
    if (fgCfg.fit === "cover") {
      targetCtx.filter = cf;
      drawCoverImageInRect(targetCtx, media, 0, 0, w, h, zoom, ang, tr.px, tr.py);
      drawLayoutOverlay(targetCtx, ovCfg, w, h);
      targetCtx.restore();
      return;
    }

    // 3. Background
    if (bgCfg.type === "blur_image" || bgCfg.type === "cover_image") {
      const blurPx = isCoverArt
        ? Math.max(18, 25 * Math.max(0.85, scaleS))
        : (bgCfg.blurRadius ? Math.max(1, bgCfg.blurRadius * scaleS * 0.6) : 0);
      const bright = bgCfg.brightness != null ? bgCfg.brightness : 0.75;
      const bgOps = [];
      if (cf !== "none") bgOps.push(cf);
      if (blurPx > 0) bgOps.push(`blur(${blurPx.toFixed(1)}px)`);
      bgOps.push(`brightness(${bright})`);
      targetCtx.save();
      targetCtx.filter = bgOps.join(" ");
      const bgS = Math.max(w / media.w, h / media.h) * (bgCfg.scale || 1.2);
      const bdw = media.w * bgS;
      const bdh = media.h * bgS;
      targetCtx.drawImage(media.el, (w - bdw) / 2, (h - bdh) / 2, bdw, bdh);
      targetCtx.restore();
    } else {
      targetCtx.fillStyle = bgCfg.color || "#000000";
      targetCtx.fillRect(0, 0, w, h);
    }

    // 4. Foreground contain/square card (with optional padding, frameColor, border, rotationDeg, shadow)
    const padCfg = fgCfg.padding || {};
    const pt = Math.round((padCfg.top || 0) * scaleS);
    const pl = Math.round((padCfg.left || 0) * scaleS);
    const pr = Math.round((padCfg.right || 0) * scaleS);
    const pb = Math.round((padCfg.bottom || 0) * scaleS);

    const fgScale = fgCfg.scale || 0.88;
    let maxCW = w * fgScale;
    if (ovCfg && ovCfg.type === "film_sprockets") {
      const stripW = Math.max(5, Math.round(Math.min(w, h) * 0.068));
      maxCW = Math.min(maxCW, Math.max(24, w - 2 * stripW - 6));
    }
    const maxCH = h * fgScale;
    const availW = Math.max(12, maxCW - pl - pr);
    const availH = Math.max(12, maxCH - pt - pb);
    let iw, ih;
    if (fgCfg.fit === "square") {
      const sidePx = Math.max(24, Math.round(Math.min(w, h) * fgScale - Math.max(pl + pr, pt + pb)));
      iw = sidePx;
      ih = sidePx;
    } else {
      const fit = Math.min(availW / media.w, availH / media.h);
      iw = media.w * fit;
      ih = media.h * fit;
    }
    const cw = iw + pl + pr;
    const ch = ih + pt + pb;
    const r = Math.max(0, (fgCfg.borderRadius || 0) * scaleS);
    const rotCardRad = ((fgCfg.rotationDeg || 0) * Math.PI) / 180;

    targetCtx.save();
    targetCtx.translate(w / 2, h / 2);
    if (rotCardRad) targetCtx.rotate(rotCardRad);

    // Shadow
    if (fgCfg.shadow && fgCfg.shadow !== "none") {
      targetCtx.save();
      targetCtx.filter = "none";
      targetCtx.shadowColor = "rgba(0,0,0,0.48)";
      targetCtx.shadowBlur = Math.max(6, 22 * scaleS);
      targetCtx.shadowOffsetY = Math.max(2, 6 * scaleS);
      targetCtx.beginPath();
      targetCtx.roundRect(-cw / 2, -ch / 2, cw, ch, r);
      targetCtx.fillStyle = fgCfg.frameColor || "#000000";
      targetCtx.fill();
      targetCtx.restore();
    }

    // Card frame & clipped photo
    targetCtx.save();
    targetCtx.beginPath();
    targetCtx.roundRect(-cw / 2, -ch / 2, cw, ch, r);
    targetCtx.clip();

    if (fgCfg.frameColor) {
      targetCtx.filter = "none";
      targetCtx.fillStyle = fgCfg.frameColor;
      targetCtx.fillRect(-cw / 2, -ch / 2, cw, ch);
    }

    const px0 = -cw / 2 + pl;
    const py0 = -ch / 2 + pt;
    targetCtx.filter = cf;
    drawCoverImageInRect(targetCtx, media, px0, py0, iw, ih, zoom, ang, tr.px, tr.py);
    targetCtx.restore();

    // Border stroke
    const borderSpec = parseBorderCss(fgCfg.border, scaleS);
    if (borderSpec) {
      targetCtx.save();
      targetCtx.filter = "none";
      targetCtx.strokeStyle = borderSpec.color;
      targetCtx.lineWidth = borderSpec.width;
      targetCtx.beginPath();
      targetCtx.roundRect(-cw / 2, -ch / 2, cw, ch, r);
      targetCtx.stroke();
      targetCtx.restore();
    }

    targetCtx.restore(); // undo translate/rotate
    drawLayoutOverlay(targetCtx, ovCfg, w, h);
    targetCtx.restore();
  }

  let offA = null, offB = null;
  function getOffscreen(w, h) {
    if (!offA || offA.width !== w || offA.height !== h) {
      offA = document.createElement("canvas");
      offB = document.createElement("canvas");
      offA.width = offB.width = w;
      offA.height = offB.height = h;
    }
    return [offA, offB];
  }

  // ---- Lyric Parsing & Canvas Rendering ----
  const LRC_TIME_RE = /\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]/g;
  const SRT_RANGE_RE = /(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})/;

  function parseLrcTs(m) {
    const mins = Number(m[1]);
    const secs = Number(m[2]);
    const frac = m[3] ? Number(m[3]) / (10 ** m[3].length) : 0;
    return mins * 60 + secs + frac;
  }

  function parseSrtTs(h, m, s, ms) {
    return Number(h) * 3600 + Number(m) * 60 + Number(s) + Number(ms) / 1000;
  }

  function formatLrcTs(sec) {
    const s = Math.max(0, sec);
    const m = Math.floor(s / 60);
    const rem = (s % 60).toFixed(2).padStart(5, "0");
    return `[${String(m).padStart(2, "0")}:${rem}]`;
  }

  function parseLyricsClient(rawText, totalDuration) {
    const text = (rawText || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n").trim();
    if (!text) return [];

    if (SRT_RANGE_RE.test(text)) {
      const cues = [];
      for (const block of text.split(/\n\s*\n/)) {
        const lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
        const rIdx = lines.findIndex((l) => SRT_RANGE_RE.test(l));
        if (rIdx < 0) continue;
        const m = SRT_RANGE_RE.exec(lines[rIdx]);
        const st = parseSrtTs(m[1], m[2], m[3], m[4]);
        const en = parseSrtTs(m[5], m[6], m[7], m[8]);
        const body = lines.slice(rIdx + 1).join(" ").replace(/<[^>]+>/g, "").trim();
        if (body && en > st) cues.push({ start: st, end: en, text: body });
      }
      cues.sort((a, b) => a.start - b.start);
      return cues;
    }

    if (/\[(\d{1,3}):(\d{2})(?:[.:](\d{1,3}))?\]/.test(text)) {
      let offsetSec = 0;
      const entries = [];
      for (const rawLine of text.split("\n")) {
        const line = rawLine.trim();
        if (!line) continue;
        const offM = /^\[offset:([+-]?\d+)\]$/i.exec(line);
        if (offM) {
          offsetSec = Number(offM[1]) / 1000;
          continue;
        }
        const matches = [...line.matchAll(LRC_TIME_RE)];
        if (!matches.length) continue;
        const body = line.replace(LRC_TIME_RE, "").trim();
        for (const m of matches) {
          entries.push({ start: Math.max(0, parseLrcTs(m) + offsetSec), text: body });
        }
      }
      entries.sort((a, b) => a.start - b.start);
      const cues = [];
      for (let i = 0; i < entries.length; i++) {
        if (!entries[i].text) continue;
        const nextSt = i + 1 < entries.length ? entries[i + 1].start : Math.max(entries[i].start + 4, totalDuration);
        const en = Math.max(entries[i].start + 0.4, Math.min(nextSt, entries[i].start + 8));
        cues.push({ start: entries[i].start, end: en, text: entries[i].text });
      }
      return cues;
    }

    const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) return [];
    const dur = Math.max(1, totalDuration || 30);
    const lead = Math.min(0.4, dur * 0.05);
    const step = Math.max(0.5, dur - lead * 2) / lines.length;
    return lines.map((line, i) => ({
      start: lead + i * step,
      end: lead + (i + 1) * step,
      text: line,
    }));
  }

  function findActiveLyricClient(cues, tSec, offsetSec) {
    const t = tSec - (offsetSec || 0);
    for (let i = 0; i < cues.length; i++) {
      const c = cues[i];
      if (t >= c.start && t < c.end) {
        const fIn = Math.min(0.22, (c.end - c.start) * 0.25);
        const fOut = Math.min(0.22, (c.end - c.start) * 0.25);
        let alpha = 1;
        if (fIn > 0 && t - c.start < fIn) alpha = (t - c.start) / fIn;
        else if (fOut > 0 && c.end - t < fOut) alpha = (c.end - t) / fOut;
        return { cue: c, nextCue: cues[i + 1] || null, opacity: Math.max(0, Math.min(1, alpha)) };
      }
    }
    return null;
  }

  function smartWrapLyric(targetCtx, text, maxW, maxWordsPerLine = 6) {
    const words = text.split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    if (words.length <= maxWordsPerLine && targetCtx.measureText(words.join(" ")).width <= maxW) {
      return [words.join(" ")];
    }
    const mid = Math.ceil(words.length / 2);
    let bestSplit = mid;
    let bestDiff = Infinity;
    for (let s = Math.max(1, mid - 2); s < Math.min(words.length, mid + 3); s++) {
      const l1 = words.slice(0, s).join(" ");
      const l2 = words.slice(s).join(" ");
      const w1 = targetCtx.measureText(l1).width;
      const w2 = targetCtx.measureText(l2).width;
      if (w1 <= maxW && w2 <= maxW) {
        const diff = Math.abs(w1 - w2);
        if (diff < bestDiff) {
          bestDiff = diff;
          bestSplit = s;
        }
      }
    }
    return [words.slice(0, bestSplit).join(" "), words.slice(bestSplit).join(" ")];
  }

  function easeOutBack(t) {
    const c1 = 1.70158;
    const c3 = c1 + 1;
    const c = Math.max(0, Math.min(1, t));
    return 1 + c3 * ((c - 1) ** 3) + c1 * ((c - 1) ** 2);
  }

  function getActiveLyricCues(totalDuration) {
    if (state.lyricCues && state.lyricCues.length) {
      return state.lyricCues;
    }
    return parseLyricsClient(state.lyricsText, totalDuration);
  }

  function getLyricStyleObj() {
    const list = (state.meta && state.meta.lyricStyles) || [];
    const base = list.find((s) => s.id === state.lyricsStyle) || list[0] || {
      id: "modern_clean",
      config: { fontFamily: "Inter, sans-serif", fontWeight: 700, fontSizePercent: 4.2, textColor: "#FFFFFF", textShadow: "0 4px 12px rgba(0,0,0,0.85)", backgroundBox: "none" },
    };
    const lc = state.lyricCustom || {};
    const cfg = { ...(base.config || {}) };
    const baseColor = cfg.textColor || "#FFFFFF";
    const hasCustomTextColor = Boolean(lc.textColor);
    if (lc.fontFamily) cfg.fontFamily = lc.fontFamily;
    if (lc.fontItalic) cfg.fontItalic = true;
    if (lc.textColor) cfg.textColor = lc.textColor;
    cfg.baseTextColor = baseColor;
    cfg.hasCustomTextColor = hasCustomTextColor;
    if (lc.strokeEnabled === true) {
      cfg.strokeColor = lc.strokeColor || "#000000";
      cfg.strokeWidthPx = cfg.strokeWidthPx || 2.5;
    } else if (lc.strokeEnabled === false) {
      cfg.strokeColor = null;
      cfg.strokeWidthPx = 0;
    }
    return { ...base, config: cfg };
  }

  function getLyricAnimObj() {
    const list = (state.meta && state.meta.lyricAnimations) || [];
    return list.find((a) => a.id === state.lyricsAnimation) || list[0] || {
      id: "karaoke_word_highlight",
      config: { type: "word_highlight", inactiveOpacity: 0.45, activeColor: "#FFD700" },
    };
  }

  function getLyricPositionObj() {
    const list = (state.meta && state.meta.lyricPositions) || [];
    return list.find((p) => p.id === state.lyricsPosition) || list[0] || { id: "bottom_safe", yPercent: 76 };
  }

  function wrapTextGreedyClient(targetCtx, text, maxW, maxLines = 4) {
    const words = String(text || "").trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const two = smartWrapLyric(targetCtx, text, maxW);
    if (two.every((ln) => targetCtx.measureText(ln).width <= maxW)) return two;
    const lines = [];
    let cur = words[0];
    for (let i = 1; i < words.length; i++) {
      const w = words[i];
      const cand = `${cur} ${w}`;
      if (targetCtx.measureText(cand).width <= maxW) {
        cur = cand;
      } else {
        lines.push(cur);
        cur = w;
      }
    }
    if (cur) lines.push(cur);
    if (lines.length > maxLines) {
      const kept = lines.slice(0, maxLines - 1);
      kept.push(lines.slice(maxLines - 1).join(" "));
      return kept;
    }
    return lines;
  }

  function getDefaultTransformBox(key, w = 360, h = 640) {
    const cw = Math.max(64, w || (els.previewCanvas && els.previewCanvas.width) || 360);
    const ch = Math.max(64, h || (els.previewCanvas && els.previewCanvas.height) || 640);
    if (key === "lyric") {
      const pos = getLyricPositionObj();
      const lc = state.lyricCustom || {};
      const boxH = 0.16;
      let y = 0.62;
      if (lc.yPercent != null) {
        y = Math.max(0.02, Math.min(1 - boxH - 0.02, Number(lc.yPercent) / 100 - boxH / 2));
      } else if (pos.id === "top_safe") {
        y = 0.10;
      } else if (pos.id === "center") {
        y = 0.42;
      } else {
        y = state.aspectRatio === "9:16" ? 0.62 : 0.72;
      }
      return { x: 0.07, y, w: 0.86, h: boxH };
    }
    if (key === "visualizer") {
      return { x: 0.04, y: 0.89, w: 0.92, h: 0.085 };
    }
    if (key === "song_badge") {
      return { x: 0.045, y: 0.045, w: 0.56, h: 0.095 };
    }
    // vinyl (1:1 visual square)
    const minD = Math.min(cw, ch);
    const discSz = Math.max(36, Math.round(minD * 0.13));
    const pad = Math.max(10, Math.round(minD * 0.032));
    const vz = state.visualizer || {};
    let waveLift = 0;
    if (vz.waveformEnabled) {
      const vb = getNormalizedBox("visualizer", cw, ch);
      if (vb.y > 0.65) {
        waveLift = Math.round(vb.h * ch) + Math.max(8, Math.round(ch * 0.025));
      }
    }
    const nw = Math.min(0.85, discSz / cw);
    const nh = Math.min(0.85, discSz / ch);
    const nx = Math.max(0, Math.min(1 - nw, pad / cw));
    const ny = Math.max(0, Math.min(1 - nh, (ch - pad - discSz - waveLift) / ch));
    return { x: nx, y: ny, w: nw, h: nh };
  }

  function clampNormalizedBox(raw, key, w = 360, h = 640) {
    const cw = Math.max(64, w || (els.previewCanvas && els.previewCanvas.width) || 360);
    const ch = Math.max(64, h || (els.previewCanvas && els.previewCanvas.height) || 640);
    const def = getDefaultTransformBox(key, cw, ch);
    const src = raw && typeof raw === "object" ? raw : def;
    let bw = Number(src.w) > 0 ? Number(src.w) : def.w;
    let bh = Number(src.h) > 0 ? Number(src.h) : def.h;
    let bx = Number.isFinite(Number(src.x)) ? Number(src.x) : def.x;
    let by = Number.isFinite(Number(src.y)) ? Number(src.y) : def.y;

    if (key === "vinyl") {
      const minPx = 32;
      const maxPx = Math.min(cw, ch) * 0.85;
      const px = Math.max(minPx, Math.min(maxPx, Math.min(bw * cw, bh * ch)));
      bw = px / cw;
      bh = px / ch;
    } else {
      const minW = key === "visualizer" ? 0.10 : (key === "song_badge" ? 0.18 : 0.15);
      const minH = key === "visualizer" ? 0.035 : (key === "song_badge" ? 0.045 : 0.05);
      bw = Math.max(minW, Math.min(1.0, bw));
      bh = Math.max(minH, Math.min(1.0, bh));
    }
    bx = Math.max(0.0, Math.min(1.0 - bw, bx));
    by = Math.max(0.0, Math.min(1.0 - bh, by));
    return {
      x: Number(bx.toFixed(4)),
      y: Number(by.toFixed(4)),
      w: Number(bw.toFixed(4)),
      h: Number(bh.toFixed(4)),
    };
  }

  function getNormalizedBox(key, w, h) {
    const cw = w || (els.previewCanvas && els.previewCanvas.width) || 360;
    const ch = h || (els.previewCanvas && els.previewCanvas.height) || 640;
    const custom = state.boxCustomized && state.boxCustomized[key] && state.transformBoxes && state.transformBoxes[key];
    return clampNormalizedBox(custom || getDefaultTransformBox(key, cw, ch), key, cw, ch);
  }

  function getExportNormalizedBox(key) {
    const [vw, vh] = getTargetVideoDims();
    return getNormalizedBox(key, vw, vh);
  }

  function computeLyricTopY(h, blockH, w = 360) {
    if (state.boxCustomized && state.boxCustomized.lyric && state.transformBoxes && state.transformBoxes.lyric) {
      const lb = getNormalizedBox("lyric", w, h);
      const cy = (lb.y + lb.h / 2) * h;
      return Math.max(4, Math.min(h - blockH - 4, Math.round(cy - blockH / 2)));
    }
    const pos = getLyricPositionObj();
    const lc = state.lyricCustom || {};
    const yPct = lc.yPercent != null ? Number(lc.yPercent) : (pos.yPercent || 76);
    if (state.aspectRatio === "9:16" && pos.id === "bottom_safe" && yPct >= 76) {
      // Safe zone: at least 16% clearance from bottom edge of 9:16 video
      return Math.max(8, Math.round(h * 0.84) - blockH);
    }
    const yCenter = Math.round(h * (yPct / 100));
    return Math.max(8, Math.min(h - blockH - 8, yCenter - Math.round(blockH / 2)));
  }

  function drawStyledLyricText(targetCtx, text, x, y, styleObj, fillOverride = null) {
    const cfg = styleObj.config || {};
    const preset = state.textStylePreset || "clean_shadow";
    const fillCol = fillOverride || cfg.textColor || "#FFFFFF";
    const useNeon = preset === "neon_glow" || (styleObj.id === "neon_night_glow" && !(state.lyricCustom && state.lyricCustom.textColor));
    targetCtx.save();
    if (preset === "outline_hollow") {
      targetCtx.lineJoin = "round";
      targetCtx.lineWidth = Math.max(2, cfg.strokeWidthPx || 3.0);
      targetCtx.strokeStyle = cfg.strokeColor || fillCol;
      targetCtx.strokeText(text, x, y);
      targetCtx.restore();
      return;
    }
    if (preset === "hard_3d") {
      targetCtx.fillStyle = "#000000";
      targetCtx.fillText(text, x + 2, y + 2);
      targetCtx.fillText(text, x + 4, y + 4);
    } else if (useNeon) {
      const glowCol = preset === "neon_glow" ? fillCol : "#00FFFF";
      targetCtx.shadowColor = preset === "neon_glow" ? glowCol : "#0088FF";
      targetCtx.shadowBlur = 16;
      targetCtx.fillStyle = fillCol;
      targetCtx.fillText(text, x, y);
      targetCtx.shadowColor = glowCol;
      targetCtx.shadowBlur = 7;
      targetCtx.fillText(text, x, y);
      targetCtx.restore();
      return;
    } else if (cfg.textShadow || preset === "clean_shadow") {
      targetCtx.shadowColor = "rgba(0,0,0,0.85)";
      targetCtx.shadowBlur = 6;
      targetCtx.shadowOffsetY = 2;
    }
    if (cfg.strokeColor && cfg.strokeWidthPx) {
      targetCtx.strokeStyle = cfg.strokeColor;
      targetCtx.lineWidth = Math.max(1.5, cfg.strokeWidthPx);
      targetCtx.lineJoin = "round";
      targetCtx.strokeText(text, x, y);
    }
    targetCtx.fillStyle = fillCol;
    targetCtx.fillText(text, x, y);
    targetCtx.restore();
  }

  let lastKineticKey = "";

  function hideKineticDomOverlay() {
    if (!els.lyricDomOverlay) return;
    if (!els.lyricDomOverlay.classList.contains("hidden")) {
      els.lyricDomOverlay.classList.add("hidden");
      els.lyricDomOverlay.innerHTML = "";
    }
    lastKineticKey = "";
  }

  function renderKineticDomOverlay(cue, lines, styleObj, animObj, w, h, elapsed, dur, mainPx, scaleS, lyricBoxGeom = null, multiContext = null) {
    const ov = els.lyricDomOverlay;
    const canvas = els.previewCanvas;
    if (!ov || !canvas) return;

    const cW = canvas.offsetWidth || w;
    const cH = canvas.offsetHeight || h;
    ov.style.left = `${canvas.offsetLeft}px`;
    ov.style.top = `${canvas.offsetTop}px`;
    ov.style.width = `${cW}px`;
    ov.style.height = `${cH}px`;
    ov.classList.remove("hidden");

    const domScale = cH / Math.max(1, h);
    const scfg = styleObj.config || {};
    const acfg = animObj.config || {};
    const atype = acfg.type || "kinetic_sweep";
    const preset = state.textStylePreset || "clean_shadow";
    const lh = Math.round(mainPx * 1.32);
    const bgBox = preset === "cinema_pill"
      ? { enabled: true, color: "rgba(10, 14, 24, 0.78)", paddingX: 20, paddingY: 10, borderRadius: 16 }
      : (scfg.backgroundBox && scfg.backgroundBox.enabled ? scfg.backgroundBox : null);
    const padX = bgBox ? Math.round((bgBox.paddingX || 18) * scaleS) : Math.round(mainPx * 0.5);
    const padY = bgBox ? Math.round((bgBox.paddingY || 8) * scaleS) : Math.round(mainPx * 0.3);
    const extraMultiH = multiContext ? Math.round(mainPx * 2.3) : 0;
    const boxH = lines.length * lh + padY * 2 + extraMultiH;
    const yTopCanvas = computeLyricTopY(h, boxH, w);
    const yTopDom = Math.round(yTopCanvas * domScale);
    const cxDom = lyricBoxGeom ? ((lyricBoxGeom.cx / w) * cW) : (cW * 0.5);
    const maxWDom = lyricBoxGeom ? Math.max(48, Math.round((lyricBoxGeom.bw / w) * cW * 0.94)) : Math.round(cW * 0.9);
    const fontPxDom = Math.max(10, Math.round(mainPx * domScale));
    const fam = scfg.fontFamily || `"Segoe UI", sans-serif`;
    const wt = scfg.fontWeight || 700;
    const activeCol = scfg.hasCustomTextColor ? scfg.textColor : (acfg.activeColor || "#FFD700");
    const baseCol = scfg.baseTextColor || "#FFFFFF";
    const prevTxt = multiContext && multiContext.prevText ? multiContext.prevText : "";
    const nextTxt = multiContext && multiContext.nextText ? multiContext.nextText : "";

    const key = [
      cue.start, cue.end, cue.text, atype, styleObj.id, preset, Boolean(multiContext), prevTxt, nextTxt,
      state.lyricsSize, state.lyricsPosition, state.aspectRatio, JSON.stringify(state.lyricCustom || {}),
      Math.round(cW), Math.round(cH), Math.round(cxDom), Math.round(maxWDom), Math.round(yTopDom),
      state.preview.playing ? "play" : "scrub",
    ].join("|");

    let box = ov.firstElementChild;
    const needRebuild = !box || lastKineticKey !== key || !state.preview.playing;
    if (needRebuild) {
      lastKineticKey = key;
      ov.innerHTML = "";
      box = document.createElement("div");
      box.className = "lyric-dom-box";
      if (preset === "neon_glow") box.classList.add("kt-surface-neon");
      else if (preset === "hard_3d") box.classList.add("kt-surface-hard3d");
      else if (preset === "outline_hollow") box.classList.add("kt-surface-hollow");
      box.style.top = `${yTopDom}px`;
      box.style.left = `${cxDom.toFixed(1)}px`;
      box.style.maxWidth = `${maxWDom}px`;
      box.style.fontFamily = fam;
      box.style.fontStyle = scfg.fontItalic ? "italic" : "";
      box.style.fontWeight = String(wt);
      box.style.fontSize = `${fontPxDom}px`;
      box.style.color = scfg.textColor || "#FFFFFF";
      box.style.setProperty("--kt-active", activeCol);
      box.style.setProperty("--kt-base", baseCol);
      box.style.setProperty("--kt-glow", scfg.textColor || "#00FFFF");
      box.style.setProperty("--kt-hollow-col", scfg.strokeColor || scfg.textColor || "#FFFFFF");
      box.style.setProperty("--kt-amp", `${Math.max(4, Math.round((acfg.amplitudePx || 10) * scaleS * domScale))}px`);
      box.style.setProperty("--kt-expand", `${Math.max(3, Math.round((acfg.maxTrackingPx || 14) * scaleS * domScale * 0.7))}px`);

      if (bgBox) {
        box.style.background = bgBox.color || "rgba(0,0,0,0.65)";
        box.style.padding = `${Math.max(2, Math.round(padY * domScale))}px ${Math.max(6, Math.round(padX * domScale))}px`;
        box.style.borderRadius = `${Math.max(4, Math.round((bgBox.borderRadius || 12) * scaleS * domScale))}px`;
      } else if (scfg.textShadow && atype !== "kinetic_glitch" && preset === "clean_shadow") {
        box.style.textShadow = scfg.textShadow;
      }
      if (scfg.strokeColor && scfg.strokeWidthPx && preset !== "outline_hollow") {
        const sw = Math.max(0.8, (scfg.strokeWidthPx * scaleS * domScale) / 2);
        box.style.webkitTextStroke = `${sw.toFixed(1)}px ${scfg.strokeColor}`;
      }

      if (prevTxt) {
        const pEl = document.createElement("span");
        pEl.className = "kt-apple-context";
        pEl.textContent = prevTxt;
        box.appendChild(pEl);
      }

      const allWords = lines.flatMap((ln) => ln.split(" ").filter(Boolean));
      const totalWords = Math.max(1, allWords.length);
      const hasExactWords = Array.isArray(cue.words) && cue.words.length === totalWords;
      const wordSpans = [];
      if (hasExactWords) {
        for (let wi = 0; wi < totalWords; wi++) {
          const cw = cue.words[wi];
          const ws = Number(cw.start != null ? cw.start : cue.start + dur * (wi / totalWords));
          const we = Math.max(ws + 0.05, Number(cw.end != null ? cw.end : ws + dur / totalWords));
          wordSpans.push([ws - cue.start, we - cue.start]);
        }
      } else {
        const step = dur / totalWords;
        for (let wi = 0; wi < totalWords; wi++) wordSpans.push([wi * step, (wi + 1) * step]);
      }

      let gWord = 0;
      let gChar = 0;
      lines.forEach((ln) => {
        const lineEl = document.createElement("span");
        lineEl.className = "kt-line";

        if (atype === "kinetic_expand") {
          const sp = document.createElement("span");
          sp.className = "kt-expand-line";
          sp.textContent = ln;
          sp.style.setProperty("--kt-dur", `${dur.toFixed(2)}s`);
          sp.style.setProperty("--kt-delay", `${(-elapsed).toFixed(3)}s`);
          lineEl.appendChild(sp);
        } else if (atype === "kinetic_wave") {
          Array.from(ln).forEach((ch) => {
            if (ch === " ") {
              lineEl.appendChild(document.createTextNode(" "));
            } else {
              const sp = document.createElement("span");
              sp.className = "kt-char kt-wave-char";
              sp.textContent = ch;
              const charDelay = gChar * 0.065 - elapsed;
              sp.style.setProperty("--kt-delay", `${charDelay.toFixed(3)}s`);
              lineEl.appendChild(sp);
              gChar += 1;
            }
          });
        } else {
          const words = ln.split(" ").filter(Boolean);
          words.forEach((wTxt, wi) => {
            const sp = document.createElement("span");
            sp.textContent = wTxt;
            if (atype === "kinetic_sweep") {
              const [wsRel, weRel] = wordSpans[gWord] || [0, dur];
              const wDur = Math.max(0.06, weRel - wsRel);
              sp.className = "kt-word kt-sweep-word";
              sp.style.setProperty("--kt-dur", `${wDur.toFixed(3)}s`);
              sp.style.setProperty("--kt-delay", `${(wsRel - elapsed).toFixed(3)}s`);
            } else if (atype === "kinetic_gradient") {
              sp.className = "kt-word kt-grad-word";
              sp.style.setProperty("--kt-delay", `${(gWord * 0.14 - elapsed).toFixed(3)}s`);
            } else if (atype === "kinetic_glitch") {
              sp.className = "kt-word kt-glitch-word";
              sp.style.setProperty("--kt-delay", `${(gWord * 0.09 - elapsed).toFixed(3)}s`);
            }
            lineEl.appendChild(sp);
            if (wi < words.length - 1) lineEl.appendChild(document.createTextNode(" "));
            gWord += 1;
          });
        }
        box.appendChild(lineEl);
      });
      if (nextTxt) {
        const nEl = document.createElement("span");
        nEl.className = "kt-apple-context";
        nEl.textContent = nextTxt;
        box.appendChild(nEl);
      }
      ov.appendChild(box);
    }
    box.classList.toggle("is-paused", !state.preview.playing);
  }

  function drawVisualizerToContext(targetCtx, w, h, totalDuration, tSec) {
    const vz = state.visualizer || {};
    if (!vz.waveformEnabled && !vz.vinylEnabled) return;

    // 1. Live Web Audio frequency waveform (normalized visualizer_box)
    if (vz.waveformEnabled) {
      const vb = getNormalizedBox("visualizer", w, h);
      const startX = Math.round(vb.x * w);
      const topY = Math.round(vb.y * h);
      const barAreaW = Math.max(36, Math.round(vb.w * w));
      const waveH = Math.max(14, Math.round(vb.h * h));
      const bars = Math.max(16, Math.min(48, Math.round(barAreaW / 7)));
      const baseY = topY + waveH / 2;
      const barStep = barAreaW / bars;
      const barW = Math.max(2, Math.floor(barStep * 0.62));

      let freq = null;
      const activePlayEl =
        (state.audio && !els.audioPreviewPlayer.paused) ? els.audioPreviewPlayer
          : (state.audio2 && state.audio2.data && els.audio2PreviewPlayer && !els.audio2PreviewPlayer.paused) ? els.audio2PreviewPlayer
            : null;
      if (state.preview.playing && window.__vfxAnalyser && window.__vfxFreqData && activePlayEl) {
        try {
          window.__vfxAnalyser.getByteFrequencyData(window.__vfxFreqData);
          freq = window.__vfxFreqData;
        } catch (e) {
          freq = null;
        }
      }

      const grad = targetCtx.createLinearGradient(startX, 0, startX + barAreaW, 0);
      grad.addColorStop(0, "rgba(56, 189, 248, 0.80)");
      grad.addColorStop(0.5, "rgba(168, 85, 247, 0.78)");
      grad.addColorStop(1, "rgba(236, 72, 153, 0.80)");

      targetCtx.save();
      targetCtx.fillStyle = grad;
      const lyricTrackPeaks = getAudioTrackObj(state.lyricSource).peaks;
      const peaks = (lyricTrackPeaks && lyricTrackPeaks.length)
        ? lyricTrackPeaks
        : ((state.audioPeaks && state.audioPeaks.length) ? state.audioPeaks : (state.audio2 && state.audio2.peaks) || []);
      for (let i = 0; i < bars; i++) {
        let norm = 0.14;
        if (freq && freq.length > 0) {
          const binIdx = Math.min(freq.length - 1, Math.floor((i / bars) * (freq.length * 0.65)));
          norm = Math.max(0.08, freq[binIdx] / 255);
        } else if (peaks.length > 0) {
          const pIdx = Math.floor(((tSec * 4 + i * 0.7) % peaks.length + peaks.length) % peaks.length);
          norm = Math.max(0.10, Math.min(1, Number(peaks[pIdx]) || 0.2));
        } else {
          norm = 0.15 + 0.55 * Math.abs(Math.sin(tSec * 5.2 + i * 0.48));
        }
        const bh = Math.max(4, Math.round(waveH * norm));
        const bx = Math.round(startX + i * barStep);
        const by = Math.round(baseY - bh / 2);
        targetCtx.beginPath();
        targetCtx.roundRect(bx, by, barW, bh, Math.min(4, barW / 2));
        targetCtx.fill();
      }
      targetCtx.restore();
    }

    // 2. Spinning Vinyl Disc + Song/Artist glass pill (normalized vinyl_box)
    if (vz.vinylEnabled) {
      const nb = getNormalizedBox("vinyl", w, h);
      const discSz = Math.max(24, Math.round(Math.min(nb.w * w, nb.h * h)));
      const pad = Math.max(8, Math.round(Math.min(w, h) * 0.025));
      const dx = Math.max(0, Math.min(w - discSz, Math.round(nb.x * w)));
      const dy = Math.max(0, Math.min(h - discSz, Math.round(nb.y * h)));
      const cx = dx + discSz / 2;
      const cy = dy + discSz / 2;
      const rOuter = discSz / 2 - 1;

      targetCtx.save();
      targetCtx.translate(cx, cy);
      targetCtx.rotate((tSec * 1.35) % (Math.PI * 2));

      // Disc body & border
      targetCtx.beginPath();
      targetCtx.arc(0, 0, rOuter, 0, Math.PI * 2);
      targetCtx.fillStyle = "rgba(16, 18, 26, 0.94)";
      targetCtx.fill();
      targetCtx.lineWidth = Math.max(1.2, discSz * 0.028);
      targetCtx.strokeStyle = "rgba(148, 163, 184, 0.55)";
      targetCtx.stroke();

      // Grooves
      targetCtx.lineWidth = 1;
      targetCtx.strokeStyle = "rgba(100, 116, 139, 0.45)";
      [0.84, 0.70, 0.56].forEach((f) => {
        targetCtx.beginPath();
        targetCtx.arc(0, 0, rOuter * f, 0, Math.PI * 2);
        targetCtx.stroke();
      });

      // Rotating inner colored label
      const rLbl = Math.max(6, rOuter * 0.36);
      targetCtx.beginPath();
      targetCtx.arc(0, 0, rLbl, 0, Math.PI * 2);
      targetCtx.fillStyle = "#ec4899";
      targetCtx.fill();
      targetCtx.beginPath();
      targetCtx.moveTo(0, 0);
      targetCtx.arc(0, 0, rLbl, 0.3, 2.1);
      targetCtx.closePath();
      targetCtx.fillStyle = "#6366f1";
      targetCtx.fill();

      // Highlight arc
      targetCtx.beginPath();
      targetCtx.arc(0, 0, rOuter * 0.88, 3.6, 4.7);
      targetCtx.strokeStyle = "rgba(255, 255, 255, 0.35)";
      targetCtx.lineWidth = Math.max(1.5, discSz * 0.035);
      targetCtx.stroke();

      // Center hole
      targetCtx.beginPath();
      targetCtx.arc(0, 0, Math.max(2, rOuter * 0.09), 0, Math.PI * 2);
      targetCtx.fillStyle = "#0f172a";
      targetCtx.fill();
      targetCtx.restore();

      const titleTxt = (vz.songTitle || "").trim();
      const artistTxt = (vz.artistName || "").trim();
      if (titleTxt || artistTxt) {
        const mainLine = titleTxt || artistTxt;
        const subLine = titleTxt && artistTxt ? artistTxt : "";
        const bx = dx + discSz + Math.max(6, Math.round(pad * 0.55));
        const fMain = Math.max(9, Math.round(discSz * 0.25));
        const fSub = Math.max(8, Math.round(discSz * 0.20));
        targetCtx.save();
        targetCtx.font = `700 ${fMain}px Inter, sans-serif`;
        const tw = targetCtx.measureText(mainLine).width;
        targetCtx.font = `400 ${fSub}px Inter, sans-serif`;
        const sw = subLine ? targetCtx.measureText(subLine).width : 0;
        const bw = Math.min(Math.max(48, w - bx - pad), Math.max(tw, sw) + 18);
        const bh = Math.min(discSz, Math.max(26, Math.round(discSz * (subLine ? 0.76 : 0.50))));
        const by = dy + Math.round((discSz - bh) / 2);

        targetCtx.fillStyle = "rgba(15, 23, 42, 0.68)";
        targetCtx.strokeStyle = "rgba(255, 255, 255, 0.20)";
        targetCtx.lineWidth = 1;
        targetCtx.beginPath();
        targetCtx.roundRect(bx, by, bw, bh, Math.min(12, bh / 2));
        targetCtx.fill();
        targetCtx.stroke();

        targetCtx.beginPath();
        targetCtx.rect(bx + 6, by, Math.max(10, bw - 12), bh);
        targetCtx.clip();
        targetCtx.textAlign = "left";
        targetCtx.textBaseline = "middle";
        if (subLine) {
          targetCtx.font = `700 ${fMain}px Inter, sans-serif`;
          targetCtx.fillStyle = "#ffffff";
          targetCtx.fillText(mainLine, bx + 9, by + bh * 0.34);
          targetCtx.font = `400 ${fSub}px Inter, sans-serif`;
          targetCtx.fillStyle = "#cbd5e1";
          targetCtx.fillText(subLine, bx + 9, by + bh * 0.70);
        } else {
          targetCtx.font = `700 ${fMain}px Inter, sans-serif`;
          targetCtx.fillStyle = "#ffffff";
          targetCtx.fillText(mainLine, bx + 9, by + bh * 0.5);
        }
        targetCtx.restore();
      }
    }
  }

  function drawLyricToContext(targetCtx, w, h, totalDuration, tSec) {
    if (!state.lyricsEnabled) {
      hideKineticDomOverlay();
      return;
    }
    const cues = getActiveLyricCues(totalDuration);
    if (!cues.length) {
      hideKineticDomOverlay();
      return;
    }

    const t = tSec - (state.lyricsOffset || 0);
    const activeIdx = cues.findIndex((c) => t >= c.start && t < c.end);
    if (activeIdx < 0) {
      hideKineticDomOverlay();
      return;
    }

    const cue = cues[activeIdx];
    const dur = Math.max(0.05, cue.end - cue.start);
    const elapsed = t - cue.start;
    const remaining = cue.end - t;
    const progress = Math.max(0, Math.min(1, elapsed / dur));

    const styleObj = getLyricStyleObj();
    const scfg = styleObj.config || {};
    const animObj = getLyricAnimObj();
    const acfg = animObj.config || {};
    const atype = acfg.type || "word_highlight";

    const lb = getNormalizedBox("lyric", w, h);
    const bx = lb.x * w;
    const by = lb.y * h;
    const bw = lb.w * w;
    const bh = lb.h * h;
    const cx = bx + bw / 2;
    const hasCustomLyricBox = Boolean(state.boxCustomized && state.boxCustomized.lyric);
    const boxHScale = hasCustomLyricBox ? Math.max(0.55, Math.min(2.4, lb.h / 0.16)) : 1.0;

    const [vw, vh] = getTargetVideoDims();
    const scaleS = Math.min(w, h) / Math.min(vw, vh);
    const mult = { small: 0.84, medium: 1.0, large: 1.22 }[state.lyricsSize] || 1.0;
    const customScale = Math.max(0.5, Math.min(2.2, ((state.lyricCustom && state.lyricCustom.fontScalePercent) || 100) / 100));
    let mainPx = Math.max(11, Math.round(Math.min(w, h) * ((scfg.fontSizePercent || 4.2) / 100) * 1.45 * mult * customScale * boxHScale));
    const fam = scfg.fontFamily || `"Segoe UI", sans-serif`;
    const wt = scfg.fontWeight || 700;
    const italicPrefix = scfg.fontItalic ? "italic " : "";
    const maxTextW = hasCustomLyricBox ? Math.max(36, bw * 0.92) : (w * 0.86);

    // Auto-fit font size and wrapping cleanly inside lyric_box
    if (hasCustomLyricBox) {
      targetCtx.save();
      for (let iter = 0; iter < 8; iter++) {
        targetCtx.font = `${italicPrefix}${wt} ${mainPx}px ${fam}`;
        const testLines = wrapTextGreedyClient(targetCtx, cue.text, maxTextW, 4);
        const maxWMeasured = testLines.length ? Math.max(...testLines.map((ln) => targetCtx.measureText(ln).width)) : 0;
        const needH = testLines.length * mainPx * 1.32;
        if (needH <= bh * 0.94 && maxWMeasured <= maxTextW) break;
        if (mainPx <= 11) break;
        mainPx = Math.max(10, Math.round(mainPx * 0.88));
      }
      targetCtx.restore();
    }

    const subPx = Math.max(9, Math.round(mainPx * 0.78));
    const mainFont = `${italicPrefix}${wt} ${mainPx}px ${fam}`;
    const subFont = `${italicPrefix}400 ${subPx}px ${fam}`;

    if (atype.startsWith("kinetic_")) {
      targetCtx.save();
      targetCtx.font = mainFont;
      const wrapped = hasCustomLyricBox
        ? wrapTextGreedyClient(targetCtx, cue.text, maxTextW, 4)
        : smartWrapLyric(targetCtx, cue.text, maxTextW);
      targetCtx.restore();
      if (wrapped.length) {
        const multiCtx = state.multiLineLyric
          ? {
              prevText: activeIdx > 0 ? cues[activeIdx - 1].text : "",
              nextText: activeIdx + 1 < cues.length ? cues[activeIdx + 1].text : "",
            }
          : null;
        renderKineticDomOverlay(cue, wrapped, styleObj, animObj, w, h, elapsed, dur, mainPx, scaleS, { cx, bw }, multiCtx);
      } else {
        hideKineticDomOverlay();
      }
      return;
    }

    hideKineticDomOverlay();

    targetCtx.save();
    targetCtx.textBaseline = "top";

    // 1. Multi-line Spotify 3-line scroll
    if (atype === "multi_line_scroll") {
      const prevText = activeIdx > 0 ? cues[activeIdx - 1].text : "";
      const nextText = activeIdx + 1 < cues.length ? cues[activeIdx + 1].text : "";
      targetCtx.font = mainFont;
      const actLines = hasCustomLyricBox
        ? wrapTextGreedyClient(targetCtx, cue.text, maxTextW, 4)
        : smartWrapLyric(targetCtx, cue.text, maxTextW);
      const lhMain = Math.round(mainPx * 1.32);
      const lhSub = Math.round(subPx * 1.32);
      const gap = Math.max(4, Math.round(10 * scaleS));
      const totalH = lhSub + gap + actLines.length * lhMain + gap + lhSub + 16;
      const yTop = computeLyricTopY(h, totalH, w);

      targetCtx.textAlign = "center";
      let yc = yTop + 8;
      const inactOp = acfg.inactiveOpacity != null ? acfg.inactiveOpacity : 0.35;

      if (prevText) {
        targetCtx.save();
        targetCtx.font = subFont;
        targetCtx.globalAlpha = inactOp;
        if (acfg.inactiveBlurPx) targetCtx.filter = `blur(${Math.max(0.5, acfg.inactiveBlurPx * scaleS).toFixed(1)}px)`;
        targetCtx.fillStyle = scfg.baseTextColor || "#FFFFFF";
        targetCtx.fillText(smartWrapLyric(targetCtx, prevText, maxTextW)[0], cx, yc);
        targetCtx.restore();
      }
      yc += lhSub + gap;

      targetCtx.font = mainFont;
      for (const ln of actLines) {
        drawStyledLyricText(targetCtx, ln, cx, yc, styleObj);
        yc += lhMain;
      }
      yc += gap;

      if (nextText) {
        targetCtx.save();
        targetCtx.font = subFont;
        targetCtx.globalAlpha = inactOp;
        if (acfg.inactiveBlurPx) targetCtx.filter = `blur(${Math.max(0.5, acfg.inactiveBlurPx * scaleS).toFixed(1)}px)`;
        targetCtx.fillStyle = scfg.baseTextColor || "#FFFFFF";
        targetCtx.fillText(smartWrapLyric(targetCtx, nextText, maxTextW)[0], cx, yc);
        targetCtx.restore();
      }
      targetCtx.restore();
      return;
    }

    // 2. Wrapped cue inside lyric_box
    targetCtx.font = mainFont;
    const lines = hasCustomLyricBox
      ? wrapTextGreedyClient(targetCtx, cue.text, maxTextW, 4)
      : smartWrapLyric(targetCtx, cue.text, maxTextW);
    if (!lines.length) {
      targetCtx.restore();
      return;
    }

    const bgBox = (state.textStylePreset === "cinema_pill")
      ? { enabled: true, color: "rgba(10, 14, 24, 0.78)", paddingX: 20, paddingY: 10, borderRadius: 16 }
      : (scfg.backgroundBox && scfg.backgroundBox.enabled ? scfg.backgroundBox : null);
    const padX = bgBox ? Math.round((bgBox.paddingX || 18) * scaleS) : Math.round(mainPx * 0.5);
    const padY = bgBox ? Math.round((bgBox.paddingY || 8) * scaleS) : Math.round(mainPx * 0.3);
    const lh = Math.round(mainPx * 1.32);
    const widths = lines.map((ln) => targetCtx.measureText(ln).width);
    const boxW = Math.min(w - 16, Math.max(...widths) + padX * 2);
    const boxH = lines.length * lh + padY * 2;
    let yTop = computeLyricTopY(h, boxH, w);

    // Optional Apple Music 3-line context around any classic single-line animation
    if (state.multiLineLyric && atype !== "multi_line_scroll") {
      const prevText = activeIdx > 0 ? cues[activeIdx - 1].text : "";
      const nextText = activeIdx + 1 < cues.length ? cues[activeIdx + 1].text : "";
      const lhSub = Math.round(subPx * 1.32);
      const gapSub = Math.max(6, Math.round(10 * scaleS));
      targetCtx.save();
      targetCtx.font = subFont;
      targetCtx.textAlign = "center";
      targetCtx.globalAlpha = 0.4;
      targetCtx.filter = `blur(${Math.max(0.6, 1.2 * scaleS).toFixed(1)}px)`;
      targetCtx.fillStyle = scfg.baseTextColor || "#FFFFFF";
      if (prevText) {
        targetCtx.fillText(smartWrapLyric(targetCtx, prevText, maxTextW)[0], cx, Math.max(6, yTop - lhSub - gapSub));
      }
      if (nextText) {
        targetCtx.fillText(smartWrapLyric(targetCtx, nextText, maxTextW)[0], cx, Math.min(h - lhSub - 6, yTop + boxH + gapSub));
      }
      targetCtx.restore();
    }

    let opacity = 1;
    if (atype === "line_fade_slide") {
      const fin = Math.max(0.05, (acfg.fadeInMs || 300) / 1000);
      const fout = Math.max(0.05, (acfg.fadeOutMs || 250) / 1000);
      const opIn = Math.min(1, elapsed / fin);
      const opOut = Math.min(1, remaining / fout);
      opacity = Math.min(opIn, opOut);
      yTop += Math.round((acfg.offsetY || 16) * scaleS * (1 - opIn));
    }

    targetCtx.globalAlpha = Math.max(0, Math.min(1, opacity));

    if (bgBox) {
      targetCtx.save();
      targetCtx.fillStyle = bgBox.color || "rgba(0,0,0,0.65)";
      targetCtx.beginPath();
      targetCtx.roundRect(cx - boxW / 2, yTop, boxW, boxH, Math.max(4, (bgBox.borderRadius || 12) * scaleS));
      targetCtx.fill();
      targetCtx.restore();
    }

    if (atype === "char_reveal") {
      const joined = lines.join("\n");
      const nChars = Math.max(1, Math.round(progress * joined.length));
      let rev = joined.slice(0, nChars);
      if (acfg.showCursor !== false && Math.floor(elapsed * 2.5) % 2 === 0 && nChars < joined.length) {
        rev += acfg.cursorChar || "|";
      }
      targetCtx.textAlign = "center";
      rev.split("\n").slice(0, 4).forEach((ln, li) => {
        drawStyledLyricText(targetCtx, ln, cx, yTop + padY + li * lh, styleObj);
      });
    } else if (atype === "word_highlight" || atype === "word_scale") {
      const lineWords = lines.map((ln) => ln.split(" "));
      const totalWords = Math.max(1, lineWords.reduce((a, b) => a + b.length, 0));
      const wordSpans = [];
      const hasExactWords = Array.isArray(cue.words) && cue.words.length === totalWords;
      if (hasExactWords) {
        for (let wi = 0; wi < totalWords; wi++) {
          const cw = cue.words[wi];
          const ws = Number(cw.start != null ? cw.start : cue.start + dur * (wi / totalWords));
          const we = Math.max(ws + 0.04, Number(cw.end != null ? cw.end : ws + dur / totalWords));
          wordSpans.push([ws, we]);
        }
      } else {
        const step = dur / totalWords;
        for (let wi = 0; wi < totalWords; wi++) {
          const ws = cue.start + wi * step;
          wordSpans.push([ws, ws + step]);
        }
      }

      let activeIdxW = -1;
      let activeWordFrac = 0;
      for (let wi = 0; wi < wordSpans.length; wi++) {
        const [ws, we] = wordSpans[wi];
        if (t >= ws) {
          activeIdxW = wi;
          activeWordFrac = t < we ? Math.max(0, Math.min(1, (t - ws) / Math.max(0.04, we - ws))) : 1;
        }
      }

      const spaceW = targetCtx.measureText(" ").width;
      const inactOp = acfg.inactiveOpacity != null ? acfg.inactiveOpacity : 0.45;
      const activeCol = scfg.hasCustomTextColor ? scfg.textColor : (acfg.activeColor || "#FFD700");
      const inactiveCol = scfg.baseTextColor || "#FFFFFF";

      targetCtx.textAlign = "left";
      let gWord = 0;
      lineWords.forEach((lwords, li) => {
        let wx = cx - widths[li] / 2;
        const wy = yTop + padY + li * lh;
        for (const word of lwords) {
          const ww = targetCtx.measureText(word).width;
          if (atype === "word_highlight") {
            targetCtx.save();
            if (gWord <= activeIdxW) {
              drawStyledLyricText(targetCtx, word, wx, wy, styleObj, activeCol);
            } else {
              targetCtx.globalAlpha *= inactOp;
              drawStyledLyricText(targetCtx, word, wx, wy, styleObj, inactiveCol);
            }
            targetCtx.restore();
          } else {
            const [ws, we] = wordSpans[gWord] || [cue.start, cue.end];
            const isCurrent = t >= ws && t < we;
            if (isCurrent) {
              const pop = 1 + ((acfg.peakScale || 1.22) - 1) * easeOutBack(Math.min(1, activeWordFrac * 2.5));
              targetCtx.save();
              targetCtx.translate(wx + ww / 2, wy + mainPx * 0.5);
              targetCtx.scale(pop, pop);
              drawStyledLyricText(targetCtx, word, -ww / 2, -mainPx * 0.5, styleObj);
              targetCtx.restore();
            } else {
              drawStyledLyricText(targetCtx, word, wx, wy, styleObj);
            }
          }
          wx += ww + spaceW;
          gWord += 1;
        }
      });
    } else {
      targetCtx.textAlign = "center";
      lines.forEach((ln, li) => {
        drawStyledLyricText(targetCtx, ln, cx, yTop + padY + li * lh, styleObj);
      });
    }

    targetCtx.restore();
  }

  // ---- Deterministic Time-Based Particle & Intro/Outro Preview ----
  function mulberry32(seed) {
    let a = seed >>> 0;
    return () => {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  let cachedParticleSpec = { id: null, w: 0, h: 0, items: [] };
  function getParticleItems(effectObj, w, h) {
    if (!effectObj || effectObj.type !== "particles") return [];
    if (cachedParticleSpec.id === effectObj.id && cachedParticleSpec.w === w && cachedParticleSpec.h === h) {
      return cachedParticleSpec.items;
    }
    const cfg = effectObj.config || {};
    const rng = mulberry32(1337);
    const count = cfg.count || 30;
    const [vw, vh] = getTargetVideoDims();
    const scaleS = Math.min(w, h) / Math.min(vw, vh);
    const basePxPerSec = 30 * scaleS;
    const [sMin, sMax] = cfg.speedRange || [1, 3];
    const [szMin, szMax] = cfg.shape === "rain_streak" ? (cfg.lengthRange || [15, 30]) : (cfg.sizeRange || [4, 10]);
    const colors = cfg.colors || ["#FFFFFF"];
    const dir = cfg.direction || "down";
    const angRad = ((cfg.angleDeg || 15) * Math.PI) / 180;

    const items = [];
    for (let i = 0; i < count; i++) {
      const spd = (sMin + rng() * (sMax - sMin)) * basePxPerSec;
      let vx = 0, vy = 0;
      if (dir === "up") {
        vx = (-12 + rng() * 24) * scaleS;
        vy = -spd;
      } else if (dir === "down") {
        vx = (-10 + rng() * 20) * scaleS;
        vy = spd;
      } else if (dir === "down_slant") {
        vx = spd * Math.sin(angRad);
        vy = spd * Math.cos(angRad);
      } else {
        const th = rng() * Math.PI * 2;
        vx = spd * Math.cos(th);
        vy = spd * Math.sin(th);
      }
      items.push({
        x0: rng() * w,
        y0: rng() * h,
        vx,
        vy,
        size: (szMin + rng() * (szMax - szMin)) * scaleS,
        color: colors[i % colors.length],
        phase: rng() * Math.PI * 2,
        rot0: rng() * Math.PI * 2,
        rotSpd: -2.6 + rng() * 5.2,
        swayAmp: (12 + rng() * 16) * scaleS,
        swayFreq: 1.1 + rng() * 1.1,
        twinkleFreq: 2.5 + rng() * 3.0,
      });
    }
    cachedParticleSpec = { id: effectObj.id, w, h, items };
    return items;
  }

  function posMod(v, m) {
    return ((v % m) + m) % m;
  }

  function drawParticleOverlayToContext(targetCtx, w, h, tSec) {
    const list = (state.meta && state.meta.particleEffects) || [];
    const eff = list.find((e) => e.id === state.particles);
    if (!eff || eff.type === "none") return;

    const cfg = eff.config || {};
    const [vw, vh] = getTargetVideoDims();
    const scaleS = Math.min(w, h) / Math.min(vw, vh);

    targetCtx.save();
    if (cfg.blendMode === "screen") targetCtx.globalCompositeOperation = "screen";

    if (eff.type === "animated_gradient") {
      const pulse = 0.55 + 0.45 * Math.sin(tSec * (cfg.pulseSpeed || 0.5) * Math.PI * 2);
      const c1 = (cfg.colors && cfg.colors[0]) || "rgba(255,140,0,0.35)";
      const c2 = (cfg.colors && cfg.colors[1]) || "rgba(255,69,0,0.25)";
      targetCtx.globalAlpha = pulse;
      const g1 = targetCtx.createRadialGradient(w * 0.12, h * 0.15, 0, w * 0.12, h * 0.15, Math.max(w, h) * 0.55);
      g1.addColorStop(0, c1);
      g1.addColorStop(1, "transparent");
      targetCtx.fillStyle = g1;
      targetCtx.fillRect(0, 0, w, h);

      const g2 = targetCtx.createRadialGradient(w * 0.85, h * 0.30, 0, w * 0.85, h * 0.30, Math.max(w, h) * 0.5);
      g2.addColorStop(0, c2);
      g2.addColorStop(1, "transparent");
      targetCtx.fillStyle = g2;
      targetCtx.fillRect(0, 0, w, h);
      targetCtx.restore();
      return;
    }

    if (eff.type === "procedural_overlay") {
      const stepIdx = Math.floor(tSec * 12);
      const rng = mulberry32(5000 + stepIdx);
      targetCtx.fillStyle = cfg.color || "rgba(255,250,240,0.55)";
      const dustCount = cfg.dustCount || 15;
      for (let i = 0; i < dustCount; i++) {
        const dx = rng() * w;
        const dy = rng() * h;
        const dr = Math.max(1, (1 + rng() * 1.6) * scaleS);
        targetCtx.beginPath();
        targetCtx.arc(dx, dy, dr, 0, Math.PI * 2);
        targetCtx.fill();
      }
      if (rng() < (cfg.scratchFrequency || 0.25)) {
        const sx = w * (0.08 + rng() * 0.84);
        const y1 = rng() * (h * 0.5);
        const y2 = Math.min(h, y1 + h * (0.25 + rng() * 0.6));
        targetCtx.strokeStyle = cfg.color || "rgba(255,250,240,0.55)";
        targetCtx.lineWidth = Math.max(1, scaleS);
        targetCtx.beginPath();
        targetCtx.moveTo(sx, y1);
        targetCtx.lineTo(sx + (-2 + rng() * 4), y2);
        targetCtx.stroke();
      }
      targetCtx.restore();
      return;
    }

    const items = getParticleItems(eff, w, h);
    const shape = cfg.shape || "soft_circle";
    if (cfg.blur) targetCtx.filter = `blur(${Math.max(1, cfg.blur * scaleS).toFixed(1)}px)`;

    for (const p of items) {
      const swayDx = cfg.sway ? p.swayAmp * Math.sin(tSec * p.swayFreq + p.phase) : 0;
      const x = posMod(p.x0 + p.vx * tSec + swayDx, w);
      const y = posMod(p.y0 + p.vy * tSec, h);
      let alpha = 1;
      if (cfg.twinkle) {
        alpha = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(tSec * p.twinkleFreq + p.phase));
      }

      targetCtx.save();
      targetCtx.globalAlpha *= alpha;
      targetCtx.fillStyle = p.color;
      targetCtx.strokeStyle = p.color;

      if (shape === "rain_streak") {
        const ang = ((cfg.angleDeg || 12) * Math.PI) / 180;
        targetCtx.lineWidth = Math.max(1, 1.5 * scaleS);
        targetCtx.beginPath();
        targetCtx.moveTo(x, y);
        targetCtx.lineTo(x - p.size * Math.sin(ang), y - p.size * Math.cos(ang));
        targetCtx.stroke();
      } else if (shape === "confetti_rect") {
        const rot = p.rot0 + (cfg.rotate ? p.rotSpd * tSec : 0);
        const hr = Math.max(1.5, p.size * (0.4 + 0.6 * Math.abs(Math.cos(tSec * 3 + p.phase))));
        targetCtx.translate(x, y);
        targetCtx.rotate(rot);
        targetCtx.fillRect(-p.size * 0.55, -hr * 0.5, p.size * 1.1, hr);
      } else if (shape === "petal" || shape === "leaf") {
        const rot = p.rot0 + (cfg.rotate ? p.rotSpd * tSec : 0);
        targetCtx.translate(x, y);
        targetCtx.rotate(rot);
        targetCtx.beginPath();
        targetCtx.ellipse(0, 0, Math.max(2, p.size * 0.65), Math.max(1, p.size * (shape === "petal" ? 0.35 : 0.42)), 0, 0, Math.PI * 2);
        targetCtx.fill();
      } else if (shape === "glow_circle") {
        targetCtx.beginPath();
        targetCtx.arc(x, y, Math.max(1, p.size * 1.5), 0, Math.PI * 2);
        targetCtx.globalAlpha *= 0.35;
        targetCtx.fill();
        targetCtx.globalAlpha /= 0.35;
        targetCtx.beginPath();
        targetCtx.arc(x, y, Math.max(1, p.size * 0.75), 0, Math.PI * 2);
        targetCtx.fill();
      } else {
        targetCtx.beginPath();
        targetCtx.arc(x, y, Math.max(1, p.size * 0.55), 0, Math.PI * 2);
        targetCtx.fill();
      }
      targetCtx.restore();
    }
    targetCtx.restore();
  }

  let offIntro = null;
  function applyIntroOutroToContext(targetCtx, w, h, totalDuration, tSec) {
    const list = (state.meta && state.meta.introOutroEffects) || [];
    const eff = list.find((e) => e.id === state.introOutro);
    if (!eff || !eff.config || eff.config.type === "none" || totalDuration <= 0.05) return;

    const cfg = eff.config;
    const introSec = Math.min(cfg.introSec || 0, totalDuration * 0.45);
    const outroSec = Math.min(cfg.outroSec || 0, totalDuration * 0.45);
    const sm = (v) => { const c = Math.max(0, Math.min(1, v)); return c * c * (3 - 2 * c); };
    const pIn = introSec > 0 && tSec < introSec ? sm(tSec / introSec) : 1;
    const pOut = outroSec > 0 && tSec > totalDuration - outroSec ? sm((totalDuration - tSec) / outroSec) : 1;
    const vis = Math.min(pIn, pOut);
    if (vis >= 0.999) return;

    if (cfg.type === "fade_color") {
      targetCtx.save();
      targetCtx.globalAlpha = 1 - vis;
      targetCtx.fillStyle = cfg.color || "#000000";
      targetCtx.fillRect(0, 0, w, h);
      targetCtx.restore();
    } else if (cfg.type === "curtain_vertical") {
      const ch = Math.round((h / 2) * (1 - vis));
      if (ch > 0) {
        targetCtx.save();
        targetCtx.fillStyle = cfg.color || "#000000";
        targetCtx.fillRect(0, 0, w, ch);
        targetCtx.fillRect(0, h - ch, w, ch);
        targetCtx.restore();
      }
    } else if (cfg.type === "scale_fade" || cfg.type === "blur_fade") {
      if (!offIntro || offIntro.width !== w || offIntro.height !== h) {
        offIntro = document.createElement("canvas");
        offIntro.width = w;
        offIntro.height = h;
      }
      const octx = offIntro.getContext("2d");
      octx.clearRect(0, 0, w, h);
      octx.drawImage(els.previewCanvas, 0, 0);

      targetCtx.save();
      targetCtx.fillStyle = "#000000";
      targetCtx.fillRect(0, 0, w, h);
      if (cfg.type === "scale_fade") {
        const sc = pIn < 1
          ? (cfg.startScale || 1.15) + (1 - (cfg.startScale || 1.15)) * pIn
          : (cfg.endScale || 0.9) + (1 - (cfg.endScale || 0.9)) * pOut;
        targetCtx.globalAlpha = vis;
        targetCtx.translate(w / 2, h / 2);
        targetCtx.scale(sc, sc);
        targetCtx.drawImage(offIntro, -w / 2, -h / 2);
      } else {
        const [vw, vh] = getTargetVideoDims();
        const scaleS = Math.min(w, h) / Math.min(vw, vh);
        const blurPx = Math.max(0.5, (cfg.maxBlurPx || 20) * scaleS * (1 - vis));
        targetCtx.filter = `blur(${blurPx.toFixed(1)}px) brightness(${(0.25 + 0.75 * vis).toFixed(3)})`;
        targetCtx.drawImage(offIntro, 0, 0);
      }
      targetCtx.restore();
    }
  }

  function drawBlendOverlayCanvas(w, h, tSec) {
    const bc = els.blendOverlayCanvas;
    if (!bc) return;
    const mode = state.blendOverlay || "none";
    const op = Math.max(0, Math.min(1, Number(state.blendOverlayOpacity || 0) / 100));
    if (mode === "none" || op <= 0.005 || !state.slides.length) {
      bc.classList.add("hidden");
      return;
    }
    bc.classList.remove("hidden");
    bc.style.opacity = op.toFixed(3);
    bc.style.mixBlendMode = mode === "film_grain" ? "overlay" : "screen";
    const bctx = bc.getContext("2d");
    bctx.clearRect(0, 0, w, h);

    if (mode === "light_leak") {
      const phase = ((tSec / 2.5) * Math.PI * 2);
      const cx1 = w * (0.18 + 0.12 * Math.sin(phase));
      const cy1 = h * (0.22 + 0.10 * Math.cos(phase));
      const cx2 = w * (0.82 - 0.12 * Math.cos(phase));
      const cy2 = h * (0.68 + 0.12 * Math.sin(phase));
      const rMax = Math.max(w, h) * 0.62;
      const g1 = bctx.createRadialGradient(cx1, cy1, 0, cx1, cy1, rMax);
      g1.addColorStop(0, "rgba(255, 140, 35, 0.92)");
      g1.addColorStop(1, "rgba(255, 140, 35, 0)");
      bctx.fillStyle = g1;
      bctx.fillRect(0, 0, w, h);

      const g2 = bctx.createRadialGradient(cx2, cy2, 0, cx2, cy2, rMax * 0.9);
      g2.addColorStop(0, "rgba(185, 65, 245, 0.85)");
      g2.addColorStop(1, "rgba(185, 65, 245, 0)");
      bctx.fillStyle = g2;
      bctx.fillRect(0, 0, w, h);
    } else if (mode === "film_grain") {
      const stepIdx = Math.floor(tSec * 15);
      const rng = mulberry32(4200 + stepIdx);
      const step = Math.max(3, Math.round(Math.min(w, h) / 100));
      for (let y = 0; y < h; y += step) {
        for (let x = 0; x < w; x += step) {
          const v = Math.floor(95 + rng() * 145);
          bctx.fillStyle = `rgba(${v},${v},${v},0.28)`;
          bctx.fillRect(x, y, step, step);
        }
      }
    } else if (mode === "vintage_dust") {
      const stepIdx = Math.floor(tSec * 10);
      const rng = mulberry32(8800 + stepIdx);
      bctx.fillStyle = "rgba(238, 230, 214, 0.42)";
      for (let i = 0; i < 14; i++) {
        bctx.beginPath();
        bctx.arc(rng() * w, rng() * h, 0.8 + rng() * 0.9, 0, Math.PI * 2);
        bctx.fill();
      }
      bctx.strokeStyle = "rgba(235, 226, 208, 0.30)";
      bctx.lineWidth = 0.8;
      for (let s = 0; s < 2; s++) {
        if (rng() < 0.55) {
          const sx = w * (0.06 + rng() * 0.88);
          const y1 = rng() * h * 0.5;
          const y2 = Math.min(h, y1 + h * (0.18 + rng() * 0.47));
          bctx.beginPath();
          bctx.moveTo(sx, y1);
          bctx.lineTo(sx + (-2 + rng() * 4), y2);
          bctx.stroke();
        }
      }
      if (rng() < 0.30) {
        const hy = rng() * h;
        bctx.strokeStyle = "rgba(195, 202, 218, 0.24)";
        bctx.beginPath();
        bctx.moveTo(0, hy);
        bctx.lineTo(w, hy);
        bctx.stroke();
      }
    }
  }

  function drawThemedFrameToContext(targetCtx, w, h, totalDuration, tSec) {
    const fid = state.themedFrame || "none";
    if (!fid || fid === "none") return;
    const [vw, vh] = getTargetVideoDims();
    const scaleS = Math.min(w, h) / Math.min(vw, vh);

    targetCtx.save();
    if (fid === "spotify") {
      const cardW = Math.min(w - Math.max(12, 24 * scaleS), Math.max(150, w * 0.88));
      const cardH = Math.max(54, Math.round(Math.min(w, h) * 0.165));
      const cx0 = Math.round((w - cardW) / 2);
      const cy0 = Math.max(8, h - cardH - Math.max(10, Math.round(h * 0.045)));
      const rad = Math.max(8, Math.round(22 * scaleS));

      targetCtx.fillStyle = "rgba(14, 18, 28, 0.82)";
      targetCtx.strokeStyle = "rgba(255, 255, 255, 0.24)";
      targetCtx.lineWidth = Math.max(1, 1.5 * scaleS);
      targetCtx.beginPath();
      targetCtx.roundRect(cx0, cy0, cardW, cardH, rad);
      targetCtx.fill();
      targetCtx.stroke();

      const pad = Math.max(6, Math.round(cardH * 0.14));
      const thumbSz = Math.max(24, cardH - pad * 2);
      const tx0 = cx0 + pad;
      const ty0 = cy0 + pad;
      const firstMedia = state.slides.length ? getMediaDrawSource(state.slides[0]) : null;
      if (firstMedia) {
        targetCtx.save();
        targetCtx.beginPath();
        targetCtx.roundRect(tx0, ty0, thumbSz, thumbSz, Math.max(4, Math.round(10 * scaleS)));
        targetCtx.clip();
        drawCoverImageInRect(targetCtx, firstMedia, tx0, ty0, thumbSz, thumbSz, 1, 0, 0, 0);
        targetCtx.restore();
      } else {
        targetCtx.fillStyle = "#1ed760";
        targetCtx.beginPath();
        targetCtx.roundRect(tx0, ty0, thumbSz, thumbSz, Math.max(4, Math.round(10 * scaleS)));
        targetCtx.fill();
      }

      const btnR = Math.max(9, Math.round(cardH * 0.17));
      const btnCx = cx0 + cardW - pad - btnR;
      const btnCy = cy0 + pad + btnR + 2;
      targetCtx.fillStyle = "#1db954";
      targetCtx.beginPath();
      targetCtx.arc(btnCx, btnCy, btnR, 0, Math.PI * 2);
      targetCtx.fill();

      targetCtx.fillStyle = "#0a0e14";
      if (state.preview.playing) {
        const bw = Math.max(2, btnR * 0.25);
        const bh = Math.max(5, btnR * 0.65);
        targetCtx.fillRect(btnCx - bw * 1.4, btnCy - bh * 0.5, bw, bh);
        targetCtx.fillRect(btnCx + bw * 0.4, btnCy - bh * 0.5, bw, bh);
      } else {
        targetCtx.beginPath();
        targetCtx.moveTo(btnCx - btnR * 0.25, btnCy - btnR * 0.45);
        targetCtx.lineTo(btnCx + btnR * 0.45, btnCy);
        targetCtx.lineTo(btnCx - btnR * 0.25, btnCy + btnR * 0.45);
        targetCtx.closePath();
        targetCtx.fill();
      }

      const infoX = tx0 + thumbSz + Math.max(8, Math.round(14 * scaleS));
      const maxTW = Math.max(30, (btnCx - btnR - 8) - infoX);
      const vz = state.visualizer || {};
      const sb = state.songBadge || {};
      const titleTxt = (sb.title || vz.songTitle || "Studio Music Track").trim();
      const artistTxt = (sb.artist || vz.artistName || "Video Maker Studio").trim();
      const fT = Math.max(9, Math.round(cardH * 0.21));
      const fA = Math.max(8, Math.round(cardH * 0.155));

      targetCtx.save();
      targetCtx.beginPath();
      targetCtx.rect(infoX, ty0, maxTW, thumbSz);
      targetCtx.clip();
      targetCtx.textBaseline = "top";
      targetCtx.textAlign = "left";
      targetCtx.font = `700 ${fT}px Montserrat, sans-serif`;
      targetCtx.fillStyle = "#ffffff";
      targetCtx.fillText(titleTxt, infoX, ty0 + 1);
      targetCtx.font = `400 ${fA}px Inter, sans-serif`;
      targetCtx.fillStyle = "rgba(203, 213, 225, 0.88)";
      targetCtx.fillText(artistTxt, infoX, ty0 + Math.round(cardH * 0.26));
      targetCtx.restore();

      const barX0 = infoX;
      const barX1 = cx0 + cardW - pad;
      const barH = Math.max(3, Math.round(6 * scaleS));
      const barY0 = cy0 + cardH - pad - barH - Math.max(2, Math.round(cardH * 0.08));
      targetCtx.fillStyle = "rgba(255, 255, 255, 0.25)";
      targetCtx.beginPath();
      targetCtx.roundRect(barX0, barY0, barX1 - barX0, barH, barH / 2);
      targetCtx.fill();

      const frac = totalDuration > 0 ? Math.max(0, Math.min(1, tSec / totalDuration)) : 0;
      const fillW = Math.max(barH, (barX1 - barX0) * frac);
      targetCtx.fillStyle = "#1ed760";
      targetCtx.beginPath();
      targetCtx.roundRect(barX0, barY0, fillW, barH, barH / 2);
      targetCtx.fill();
      targetCtx.fillStyle = "#ffffff";
      targetCtx.beginPath();
      targetCtx.arc(barX0 + fillW, barY0 + barH / 2, Math.max(3, barH * 0.9), 0, Math.PI * 2);
      targetCtx.fill();
    } else if (fid === "vhs") {
      const pad = Math.max(10, Math.round(Math.min(w, h) * 0.045));
      const arm = Math.max(12, Math.round(Math.min(w, h) * 0.065));
      targetCtx.strokeStyle = "rgba(240, 246, 255, 0.88)";
      targetCtx.lineWidth = Math.max(1.5, 3.5 * scaleS);
      targetCtx.beginPath();
      targetCtx.moveTo(pad, pad + arm); targetCtx.lineTo(pad, pad); targetCtx.lineTo(pad + arm, pad);
      targetCtx.moveTo(w - pad - arm, pad); targetCtx.lineTo(w - pad, pad); targetCtx.lineTo(w - pad, pad + arm);
      targetCtx.moveTo(pad, h - pad - arm); targetCtx.lineTo(pad, h - pad); targetCtx.lineTo(pad + arm, h - pad);
      targetCtx.moveTo(w - pad - arm, h - pad); targetCtx.lineTo(w - pad, h - pad); targetCtx.lineTo(w - pad, h - pad - arm);
      targetCtx.stroke();

      targetCtx.strokeStyle = "rgba(255, 255, 255, 0.35)";
      targetCtx.lineWidth = 1;
      targetCtx.beginPath();
      targetCtx.moveTo(w / 2 - 8, h / 2); targetCtx.lineTo(w / 2 + 8, h / 2);
      targetCtx.moveTo(w / 2, h / 2 - 8); targetCtx.lineTo(w / 2, h / 2 + 8);
      targetCtx.stroke();

      const blinkOn = Math.floor(tSec * 2) % 2 === 0;
      const recR = Math.max(4, Math.round(9 * scaleS));
      const rx = pad + Math.max(12, Math.round(24 * scaleS));
      const ry = pad + Math.max(12, Math.round(22 * scaleS));
      if (blinkOn) {
        targetCtx.fillStyle = "#ff3030";
        targetCtx.beginPath();
        targetCtx.arc(rx, ry, recR, 0, Math.PI * 2);
        targetCtx.fill();
      }
      const totMs = Math.round(Math.max(0, tSec) * 1000);
      const mm = String(Math.floor(totMs / 60000) % 60).padStart(2, "0");
      const ss = String(Math.floor(totMs / 1000) % 60).padStart(2, "0");
      const cs = String(Math.floor((totMs % 1000) / 10)).padStart(2, "0");
      const fVhs = Math.max(10, Math.round(Math.min(w, h) * 0.032));
      targetCtx.font = `700 ${fVhs}px "Courier New", monospace`;
      targetCtx.fillStyle = "rgba(245, 248, 255, 0.92)";
      targetCtx.textAlign = "left";
      targetCtx.textBaseline = "middle";
      targetCtx.fillText(`REC 00:${mm}:${ss}:${cs}`, rx + recR + 7, ry);
      targetCtx.textAlign = "right";
      targetCtx.fillText("SP ▶", w - pad - 8, ry);
    } else if (fid === "retro_win") {
      const m = Math.max(6, Math.round(Math.min(w, h) * 0.028));
      const tbH = Math.max(18, Math.round(Math.min(w, h) * 0.048));
      const bw = Math.max(2, Math.round(3 * scaleS));
      targetCtx.strokeStyle = "#c0c4cc";
      targetCtx.lineWidth = bw * 2;
      targetCtx.strokeRect(m, m, w - m * 2, h - m * 2);

      const tbX = m + bw;
      const tbY = m + bw;
      const tbW = w - m * 2 - bw * 2;
      const grad = targetCtx.createLinearGradient(tbX, tbY, tbX + tbW, tbY);
      grad.addColorStop(0, "#0a246a");
      grad.addColorStop(1, "#266ac2");
      targetCtx.fillStyle = grad;
      targetCtx.fillRect(tbX, tbY, tbW, tbH);

      const fWin = Math.max(9, Math.round(tbH * 0.52));
      const sb = state.songBadge || {};
      const vz = state.visualizer || {};
      const winTitle = `Studio95 - ${(sb.title || vz.songTitle || "VideoMaker").trim()}`;
      targetCtx.font = `700 ${fWin}px "Segoe UI", sans-serif`;
      targetCtx.fillStyle = "#ffffff";
      targetCtx.textAlign = "left";
      targetCtx.textBaseline = "middle";
      targetCtx.fillText(winTitle.slice(0, 34), tbX + 8, tbY + tbH / 2);

      const btnSz = Math.max(11, tbH - 6);
      const by0 = tbY + Math.round((tbH - btnSz) / 2);
      ["×", "□", "_"].forEach((glyph, bi) => {
        const bx0 = tbX + tbW - 4 - (bi + 1) * (btnSz + 3);
        targetCtx.fillStyle = "#c4c8d0";
        targetCtx.fillRect(bx0, by0, btnSz, btnSz);
        targetCtx.strokeStyle = "#40444c";
        targetCtx.lineWidth = 1;
        targetCtx.strokeRect(bx0, by0, btnSz, btnSz);
        targetCtx.fillStyle = "#111111";
        targetCtx.font = `700 ${Math.max(8, Math.round(btnSz * 0.65))}px sans-serif`;
        targetCtx.textAlign = "center";
        targetCtx.fillText(glyph, bx0 + btnSz / 2, by0 + btnSz / 2);
      });
    }
    targetCtx.restore();
  }

  function drawSongBadgeToContext(targetCtx, w, h) {
    const sb = state.songBadge || {};
    if (!sb.enabled) return;
    const titleTxt = (sb.title || "").trim();
    const artistTxt = (sb.artist || "").trim();
    if (!titleTxt && !artistTxt) return;

    const nb = getNormalizedBox("song_badge", w, h);
    const bx = Math.round(nb.x * w);
    const by = Math.round(nb.y * h);
    const bw = Math.max(70, Math.round(nb.w * w));
    const bh = Math.max(28, Math.round(nb.h * h));
    const rad = Math.max(6, Math.min(16, Math.round(bh / 3)));

    targetCtx.save();
    targetCtx.fillStyle = "rgba(15, 20, 32, 0.78)";
    targetCtx.strokeStyle = "rgba(255, 255, 255, 0.25)";
    targetCtx.lineWidth = 1;
    targetCtx.beginPath();
    targetCtx.roundRect(bx, by, bw, bh, rad);
    targetCtx.fill();
    targetCtx.stroke();

    targetCtx.beginPath();
    targetCtx.rect(bx + 6, by + 2, Math.max(10, bw - 12), bh - 4);
    targetCtx.clip();
    targetCtx.textAlign = "left";
    targetCtx.textBaseline = "top";
    const padL = Math.max(8, Math.round(bh * 0.22));
    const padT = Math.max(3, Math.round(bh * 0.12));
    const fTag = Math.max(7, Math.round(bh * 0.20));
    const fTit = Math.max(9, Math.round(bh * 0.27));
    const fArt = Math.max(8, Math.round(bh * 0.21));
    targetCtx.font = `700 ${fTag}px Inter, sans-serif`;
    targetCtx.fillStyle = "#38bdf8";
    targetCtx.fillText("♪ NOW PLAYING", bx + padL, by + padT);
    targetCtx.font = `700 ${fTit}px "Be Vietnam Pro", Inter, sans-serif`;
    targetCtx.fillStyle = "#ffffff";
    targetCtx.fillText(titleTxt || artistTxt, bx + padL, by + padT + fTag + 2);
    if (titleTxt && artistTxt) {
      targetCtx.font = `400 ${fArt}px "Be Vietnam Pro", Inter, sans-serif`;
      targetCtx.fillStyle = "#cbd5e1";
      targetCtx.fillText(artistTxt, bx + padL, by + padT + fTag + fTit + 4);
    }
    targetCtx.restore();
  }

  function drawPreviewFrame() {
    syncCanvasSize();
    const w = els.previewCanvas.width;
    const h = els.previewCanvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, w, h);

    const tl = computePreviewTimeline();
    updateTimeReadout(tl);
    renderMultiTrackTimeline(tl);
    if (!tl.segments.length) {
      els.activeSlideHint.textContent = "Chưa có ảnh";
      return;
    }

    const t = state.preview.time;
    let idx = 0;
    while (idx + 1 < tl.segments.length && t >= tl.segments[idx].end) idx++;
    const segA = tl.segments[idx];
    const localA = Math.max(0, t - segA.start);

    if (idx + 1 < tl.segments.length && t >= tl.segments[idx + 1].start && segA.overlapAfter > 0) {
      const segB = tl.segments[idx + 1];
      const localB = Math.max(0, t - segB.start);
      const raw = Math.min(1, localB / segA.overlapAfter);
      const trId = segA.transitionAfter;
      const trList = (state.meta && state.meta.transitionConfigs) || [];
      const trItem = trList.find((x) => x.id === trId);
      const tcfg = (trItem && trItem.config) || { type: "fade", easing: "easeInOutSine" };
      const p = evalEasing(raw, tcfg.easing || "easeInOutSine");

      const [cA, cB] = getOffscreen(w, h);
      const ctxA = cA.getContext("2d");
      const ctxB = cB.getContext("2d");
      ctxA.clearRect(0, 0, w, h);
      ctxB.clearRect(0, 0, w, h);

      drawSlideToContext(ctxA, segA, localA, w, h);
      drawSlideToContext(ctxB, segB, localB, w, h);

      const ttype = tcfg.type || "fade";
      if (ttype === "slide") {
        const dir = tcfg.direction || "left";
        const aShift = Math.round(p * w * 0.25);
        ctx.save();
        ctx.globalAlpha = 1 - 0.35 * p;
        ctx.drawImage(cA, dir === "right" ? aShift : -aShift, 0);
        ctx.restore();
        ctx.drawImage(cB, dir === "right" ? -(1 - p) * w : (1 - p) * w, 0);
      } else if (ttype === "push") {
        ctx.drawImage(cA, 0, -p * h);
        ctx.drawImage(cB, 0, (1 - p) * h);
      } else if (ttype === "zoom_transition") {
        const outS = tcfg.outgoingScale != null ? tcfg.outgoingScale : 1.6;
        const inS = tcfg.incomingStartScale != null ? tcfg.incomingStartScale : 0.6;
        const sA = 1 + (outS - 1) * p;
        const sB = inS + (1 - inS) * p;

        ctx.save();
        ctx.globalAlpha = 1 - p;
        ctx.translate(w / 2, h / 2);
        ctx.scale(sA, sA);
        ctx.drawImage(cA, -w / 2, -h / 2);
        ctx.restore();

        ctx.save();
        ctx.globalAlpha = p;
        ctx.translate(w / 2, h / 2);
        ctx.scale(sB, sB);
        ctx.drawImage(cB, -w / 2, -h / 2);
        ctx.restore();
      } else if (ttype === "flash_color") {
        const col = tcfg.color || "#FFFFFF";
        const sm = (v) => { const c = Math.max(0, Math.min(1, v)); return c * c * (3 - 2 * c); };
        if (raw < 0.5) {
          const k = sm(raw * 2);
          ctx.drawImage(cA, 0, 0);
          ctx.save();
          ctx.globalAlpha = k;
          ctx.fillStyle = col;
          ctx.fillRect(0, 0, w, h);
          ctx.restore();
        } else {
          const k = sm((raw - 0.5) * 2);
          ctx.drawImage(cB, 0, 0);
          ctx.save();
          ctx.globalAlpha = 1 - k;
          ctx.fillStyle = col;
          ctx.fillRect(0, 0, w, h);
          ctx.restore();
        }
      } else if (ttype === "blur_fade") {
        const [vw, vh] = getTargetVideoDims();
        const scaleS = Math.min(w, h) / Math.min(vw, vh);
        const blurPx = Math.max(0.5, (tcfg.maxBlurPx || 25) * scaleS * Math.sin(Math.PI * raw));
        ctx.save();
        ctx.filter = `blur(${blurPx.toFixed(1)}px)`;
        ctx.globalAlpha = 1 - p;
        ctx.drawImage(cA, 0, 0);
        ctx.globalAlpha = p;
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else if (ttype === "wipe") {
        const cutX = p * w;
        ctx.drawImage(cA, 0, 0);
        ctx.save();
        ctx.beginPath();
        ctx.rect(0, 0, cutX, h);
        ctx.clip();
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else if (ttype === "smooth_slide") {
        const dir = tcfg.direction || "left";
        ctx.save();
        ctx.globalAlpha = 1 - 0.30 * p;
        if (dir === "right") ctx.drawImage(cA, Math.round(p * w * 0.25), 0);
        else if (dir === "up") ctx.drawImage(cA, 0, -Math.round(p * h * 0.25));
        else ctx.drawImage(cA, -Math.round(p * w * 0.25), 0);
        ctx.restore();
        if (dir === "right") ctx.drawImage(cB, -(1 - p) * w, 0);
        else if (dir === "up") ctx.drawImage(cB, 0, (1 - p) * h);
        else ctx.drawImage(cB, (1 - p) * w, 0);
      } else if (ttype === "curtain_open") {
        const axis = tcfg.axis || "horizontal";
        ctx.drawImage(cA, 0, 0);
        ctx.save();
        ctx.beginPath();
        if (axis === "vertical") ctx.rect(0, (h * (1 - p)) / 2, w, h * p);
        else ctx.rect((w * (1 - p)) / 2, 0, w * p, h);
        ctx.clip();
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else if (ttype === "pixelize") {
        const factor = Math.max(1, Math.round(1 + Math.max(6, Math.min(w, h) / 18) * Math.sin(Math.PI * raw)));
        if (factor > 1) {
          const sw = Math.max(4, Math.floor(w / factor));
          const sh = Math.max(4, Math.floor(h / factor));
          const pCan = document.createElement("canvas");
          pCan.width = sw;
          pCan.height = sh;
          const pCtx = pCan.getContext("2d");
          ctx.save();
          ctx.imageSmoothingEnabled = false;
          pCtx.drawImage(cA, 0, 0, sw, sh);
          ctx.globalAlpha = 1 - p;
          ctx.drawImage(pCan, 0, 0, sw, sh, 0, 0, w, h);
          pCtx.clearRect(0, 0, sw, sh);
          pCtx.drawImage(cB, 0, 0, sw, sh);
          ctx.globalAlpha = p;
          ctx.drawImage(pCan, 0, 0, sw, sh, 0, 0, w, h);
          ctx.restore();
        } else {
          ctx.globalAlpha = 1 - p;
          ctx.drawImage(cA, 0, 0);
          ctx.globalAlpha = p;
          ctx.drawImage(cB, 0, 0);
          ctx.globalAlpha = 1;
        }
      } else if (ttype === "radial") {
        ctx.drawImage(cA, 0, 0);
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(w / 2, h / 2);
        ctx.arc(w / 2, h / 2, Math.hypot(w, h), -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * p);
        ctx.closePath();
        ctx.clip();
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else if (ttype === "circle_open") {
        ctx.drawImage(cA, 0, 0);
        ctx.save();
        ctx.beginPath();
        ctx.arc(w / 2, h / 2, Math.hypot(w / 2, h / 2) * p, 0, 2 * Math.PI);
        ctx.clip();
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else if (ttype === "diag_tl") {
        const s = 2 * p;
        ctx.drawImage(cA, 0, 0);
        if (s > 0.001) {
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(0, 0);
          if (s <= 1) {
            ctx.lineTo(s * w, 0);
            ctx.lineTo(0, s * h);
          } else {
            ctx.lineTo(w, 0);
            ctx.lineTo(w, (s - 1) * h);
            ctx.lineTo((s - 1) * w, h);
            ctx.lineTo(0, h);
          }
          ctx.closePath();
          ctx.clip();
          ctx.drawImage(cB, 0, 0);
          ctx.restore();
        }
      } else if (ttype === "dissolve") {
        ctx.drawImage(cA, 0, 0);
        ctx.save();
        const bayer4 = [
          [0, 8, 2, 10],
          [12, 4, 14, 6],
          [3, 11, 1, 9],
          [15, 7, 13, 5],
        ];
        const cell = Math.max(3, Math.floor(Math.min(w, h) / 140));
        ctx.beginPath();
        for (let r = 0; r < 4; r++) {
          for (let c = 0; c < 4; c++) {
            if (bayer4[r][c] / 16 < p) {
              for (let y = r * cell; y < h; y += 4 * cell) {
                for (let x = c * cell; x < w; x += 4 * cell) {
                  ctx.rect(x, y, cell, cell);
                }
              }
            }
          }
        }
        ctx.clip();
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
        ctx.save();
        ctx.globalAlpha = p * 0.35;
        ctx.drawImage(cB, 0, 0);
        ctx.restore();
      } else {
        ctx.globalAlpha = 1 - p;
        ctx.drawImage(cA, 0, 0);
        ctx.globalAlpha = p;
        ctx.drawImage(cB, 0, 0);
        ctx.globalAlpha = 1;
      }
      els.activeSlideHint.textContent = `Chuyển cảnh #${idx + 1} → #${idx + 2} (${trItem ? trItem.name : trId})`;
    } else {
      drawSlideToContext(ctx, segA, localA, w, h);
      els.activeSlideHint.textContent = `${segA.slide.mediaType === "video" ? "Video" : "Ảnh"} #${idx + 1}/${tl.segments.length}: ${segA.slide.name}`;
    }

    syncVideoClipsToPreview(tl, state.preview.playing);

    drawParticleOverlayToContext(ctx, w, h, t);
    drawVisualizerToContext(ctx, w, h, tl.totalDuration, t);
    drawThemedFrameToContext(ctx, w, h, tl.totalDuration, t);
    drawBlendOverlayCanvas(w, h, t);
    drawLyricToContext(ctx, w, h, tl.totalDuration, t);
    drawSongBadgeToContext(ctx, w, h);
    applyIntroOutroToContext(ctx, w, h, tl.totalDuration, t);
    if (typeof renderTransformBoxOverlay === "function") {
      renderTransformBoxOverlay();
    }
  }

  function formatMmSs(sec) {
    const s = Math.max(0, Math.round(sec));
    const m = Math.floor(s / 60);
    const rem = s % 60;
    return `${String(m).padStart(2, "0")}:${String(rem).padStart(2, "0")}`;
  }

  function getAudioTrackObj(trackKey = "audio1") {
    if (trackKey === "audio2") {
      return {
        key: "audio2",
        label: "Audio 2",
        data: state.audio2.data,
        setData: (d) => { state.audio2.data = d; },
        getStart: () => state.audio2.startSec,
        setStart: (v) => { state.audio2.startSec = v; },
        getEnd: () => state.audio2.endSec,
        setEnd: (v) => { state.audio2.endSec = v; },
        getVolume: () => state.audio2.volume,
        setVolume: (v) => { state.audio2.volume = v; },
        getMuted: () => Boolean(state.audio2.muted),
        setMuted: (m) => { state.audio2.muted = Boolean(m); },
        getDuration: () => state.audio2.durationSec,
        setDuration: (d) => { state.audio2.durationSec = d; },
        peaks: state.audio2.peaks,
        setPeaks: (p) => { state.audio2.peaks = p; },
        getDemoPlaying: () => state.audio2.demoPlaying,
        setDemoPlaying: (b) => { state.audio2.demoPlaying = b; },
        getDemoRafId: () => state.audio2.demoRafId,
        setDemoRafId: (r) => { state.audio2.demoRafId = r; },
        getFullCues: () => state.audio2.fullTrackCues || [],
        setFullCues: (c) => { state.audio2.fullTrackCues = c || []; },
        cardEl: els.audio2Card,
        playerEl: els.audio2PreviewPlayer,
        trimmerBox: els.audio2TrimmerBox,
        trimStartDisplay: els.trimStartDisplay2,
        trimEndDisplay: els.trimEndDisplay2,
        startSecInput: els.audio2StartSecInput,
        endSecInput: els.audio2EndSecInput,
        startMmSsInput: els.audio2StartMmSsInput,
        endMmSsInput: els.audio2EndMmSsInput,
        trimDurationDisplay: els.trimDurationDisplay2,
        selectedDurText: els.selectedAudio2DurText,
        selectedDurBanner: els.selectedAudio2DurBanner,
        trimDurationChip: els.trimDurationChip2,
        dualRangeFill: els.audio2DualRangeFill,
        startRange: els.audio2StartRange,
        endRange: els.audio2EndRange,
        trimWindow: els.trimWindow2,
        waveformTrack: els.waveformTrack2,
        waveformCanvas: els.audio2WaveformCanvas,
        trimPlayhead: els.trimPlayhead2,
        volRange: els.audio2VolumeRange,
        volValue: els.audio2VolumeValue,
        muteBtn: els.btnMuteAudio2,
        btnPlaySel: els.btnPlayAudio2Selection,
        loopCheck: els.audio2LoopSelectionCheck,
        nameEl: els.audio2Name,
        clearBtn: els.btnClearAudio2,
        addBtn: els.btnAddAudio2,
        fileInput: els.fileInputAudio2,
        urlInput: els.audio2UrlInput,
        extractBtn: els.btnExtractAudio2Url,
        urlStatus: els.audio2UrlStatus,
      };
    }
    return {
      key: "audio1",
      label: "Audio 1",
      data: state.audio,
      setData: (d) => { state.audio = d; },
      getStart: () => state.audioStartSec,
      setStart: (v) => { state.audioStartSec = v; },
      getEnd: () => state.audioEndSec,
      setEnd: (v) => { state.audioEndSec = v; },
      getVolume: () => state.audioVolume,
      setVolume: (v) => { state.audioVolume = v; },
      getMuted: () => Boolean(state.audio1Muted),
      setMuted: (m) => { state.audio1Muted = Boolean(m); },
      getDuration: () => state.audioDurationSec,
      setDuration: (d) => { state.audioDurationSec = d; },
      peaks: state.audioPeaks,
      setPeaks: (p) => { state.audioPeaks = p; },
      getDemoPlaying: () => state.audioDemoPlaying,
      setDemoPlaying: (b) => { state.audioDemoPlaying = b; },
      getDemoRafId: () => state.audioDemoRafId,
      setDemoRafId: (r) => { state.audioDemoRafId = r; },
      getFullCues: () => state.fullTrackCues || [],
      setFullCues: (c) => { state.fullTrackCues = c || []; },
      cardEl: els.audio1Card,
      playerEl: els.audioPreviewPlayer,
      trimmerBox: els.audioTrimmerBox,
      trimStartDisplay: els.trimStartDisplay,
      trimEndDisplay: els.trimEndDisplay,
      startSecInput: els.audioStartSecInput,
      endSecInput: els.audioEndSecInput,
      startMmSsInput: els.audioStartMmSsInput,
      endMmSsInput: els.audioEndMmSsInput,
      trimDurationDisplay: els.trimDurationDisplay,
      selectedDurText: els.selectedAudioDurText,
      selectedDurBanner: els.selectedAudioDurBanner,
      trimDurationChip: els.trimDurationChip,
      dualRangeFill: els.audioDualRangeFill,
      startRange: els.audioStartRange,
      endRange: els.audioEndRange,
      trimWindow: els.trimWindow,
      waveformTrack: els.waveformTrack,
      waveformCanvas: els.audioWaveformCanvas,
      trimPlayhead: els.trimPlayhead,
      volRange: els.audioVolumeRange,
      volValue: els.audioVolumeValue,
      muteBtn: els.btnMuteAudio1,
      btnPlaySel: els.btnPlayAudioSelection,
      loopCheck: els.audioLoopSelectionCheck,
      nameEl: els.audioName,
      clearBtn: els.btnClearAudio,
      addBtn: els.btnAddAudio,
      fileInput: els.fileInputAudio,
      urlInput: els.audioUrlInput,
      extractBtn: els.btnExtractAudioUrl,
      urlStatus: els.audioUrlStatus,
    };
  }

  function getAudioTrimBounds(trackKey = "audio1") {
    const tr = getAudioTrackObj(trackKey);
    const tl = computePreviewTimeline();
    const videoDur = tl.totalDuration || Number(state.totalDuration) || 30;
    const apDur = tr.playerEl && isFinite(tr.playerEl.duration) ? tr.playerEl.duration : 0;
    const audioDur = Math.max(0, tr.getDuration() || apDur || 0);
    if (audioDur <= 0.05) {
      return { videoDur, audioDur: videoDur, selDur: videoDur, maxStart: 0, start: 0, end: videoDur };
    }
    const rawStart = Math.max(0, Number(tr.getStart()) || 0);
    const rawEnd = tr.getEnd();
    let end;
    if (rawEnd != null && isFinite(rawEnd) && Number(rawEnd) > 0.1) {
      end = Math.min(audioDur, Number(rawEnd));
    } else if (state.autoSyncDuration) {
      end = Math.min(audioDur, 600);
    } else {
      end = Math.min(audioDur, rawStart + videoDur);
    }
    end = Math.max(Math.min(audioDur, 0.2), end);
    const clampedStart = Math.max(0, Math.min(Math.max(0, end - 0.2), rawStart));
    tr.setStart(clampedStart);
    const selDur = Math.max(0.2, end - clampedStart);
    const maxStart = Math.max(0, audioDur - selDur);
    return {
      videoDur,
      audioDur,
      selDur,
      maxStart,
      start: clampedStart,
      end,
    };
  }

  function getSyncedTargetVideoDuration() {
    if (!state.autoSyncDuration) return null;
    const a1Active = Boolean(state.audio && !state.audio1Muted && Number(state.audioVolume) > 0.001);
    const a2Active = Boolean(state.audio2 && state.audio2.data && !state.audio2.muted && Number(state.audio2.volume) > 0.001);
    const durs = [];
    if (a1Active) durs.push(getAudioTrimBounds("audio1").selDur);
    if (a2Active) durs.push(getAudioTrimBounds("audio2").selDur);
    if (!durs.length) return null;
    return Math.max(0.5, Math.min(600, Number(Math.max(...durs).toFixed(3))));
  }

  function updateAutoSyncBadge(targetDur = null) {
    if (!els.autoSyncDurationBadge) return;
    const synced = targetDur != null ? targetDur : getSyncedTargetVideoDuration();
    const show = Boolean(state.autoSyncDuration && synced != null);
    els.autoSyncDurationBadge.classList.toggle("hidden", !show);
    if (show && els.autoSyncBadgeVal) {
      els.autoSyncBadgeVal.textContent = `${synced.toFixed(2)}s`;
    }
  }

  function renderAudioTrimmerUI(trackKey = null) {
    if (!trackKey) {
      renderAudioTrimmerUI("audio1");
      renderAudioTrimmerUI("audio2");
      return;
    }
    const tr = getAudioTrackObj(trackKey);
    if (!tr.trimmerBox) return;
    if (!tr.data) {
      tr.trimmerBox.classList.add("hidden");
      return;
    }
    tr.trimmerBox.classList.remove("hidden");
    const b = getAudioTrimBounds(trackKey);

    tr.trimStartDisplay.textContent = formatMmSs(b.start);
    tr.trimEndDisplay.textContent = formatMmSs(b.end);
    if (document.activeElement !== tr.startSecInput) {
      tr.startSecInput.max = Math.max(0, b.end - 0.2).toFixed(2);
      tr.startSecInput.value = b.start.toFixed(2);
    }
    if (document.activeElement !== tr.endSecInput) {
      tr.endSecInput.min = Math.min(b.audioDur, b.start + 0.2).toFixed(2);
      tr.endSecInput.max = b.audioDur.toFixed(2);
      tr.endSecInput.value = b.end.toFixed(2);
    }
    if (tr.startMmSsInput && document.activeElement !== tr.startMmSsInput) {
      tr.startMmSsInput.value = formatMmSsMs(b.start);
    }
    if (tr.endMmSsInput && document.activeElement !== tr.endMmSsInput) {
      tr.endMmSsInput.value = formatMmSsMs(b.end);
    }

    tr.trimDurationDisplay.textContent = `${b.selDur.toFixed(1)}s`;
    if (tr.selectedDurText) tr.selectedDurText.textContent = `${b.selDur.toFixed(2)}s`;
    if (tr.selectedDurBanner) tr.selectedDurBanner.textContent = `${b.selDur.toFixed(2)}s`;
    tr.trimDurationChip.textContent = `Nhạc gốc: ${formatMmSs(b.audioDur)}`;

    // Dual-thumb range slider sync
    tr.startRange.min = "0";
    tr.startRange.max = b.audioDur.toFixed(2);
    tr.startRange.value = b.start.toFixed(2);
    tr.startRange.disabled = b.audioDur <= 0.2;
    if (tr.endRange) {
      tr.endRange.min = "0";
      tr.endRange.max = b.audioDur.toFixed(2);
      tr.endRange.value = b.end.toFixed(2);
      tr.endRange.disabled = b.audioDur <= 0.2;
    }

    const leftPct = b.audioDur > 0 ? (b.start / b.audioDur) * 100 : 0;
    const widthPct = b.audioDur > 0 ? Math.min(100 - leftPct, (b.selDur / b.audioDur) * 100) : 100;
    tr.trimWindow.style.left = `${leftPct.toFixed(3)}%`;
    tr.trimWindow.style.width = `${Math.max(3, widthPct).toFixed(3)}%`;
    if (tr.dualRangeFill) {
      tr.dualRangeFill.style.left = `${leftPct.toFixed(3)}%`;
      tr.dualRangeFill.style.width = `${Math.max(0.5, widthPct).toFixed(3)}%`;
    }

    // Draw waveform canvas bars
    const canvas = tr.waveformCanvas;
    const rect = tr.waveformTrack.getBoundingClientRect();
    const cw = Math.max(240, Math.round(rect.width || 280));
    const ch = Math.max(48, Math.round(rect.height || 58));
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    const wctx = canvas.getContext("2d");
    wctx.clearRect(0, 0, cw, ch);
    const peaks = (tr.peaks && tr.peaks.length) ? tr.peaks : new Array(100).fill(0.35);
    const barW = cw / peaks.length;
    const startRatio = b.audioDur > 0 ? b.start / b.audioDur : 0;
    const endRatio = b.audioDur > 0 ? b.end / b.audioDur : 1;
    const accent = trackKey === "audio2" ? "#a855f7" : "#60a5fa";

    for (let i = 0; i < peaks.length; i++) {
      const r = (i + 0.5) / peaks.length;
      const inSel = r >= startRatio && r <= endRatio;
      const barH = Math.max(4, peaks[i] * (ch - 14));
      const x = i * barW;
      const y = (ch - barH) / 2;
      wctx.fillStyle = inSel ? accent : "rgba(148, 163, 184, 0.32)";
      wctx.fillRect(x + 0.5, y, Math.max(1, barW - 1.4), barH);
    }
  }

  function renderMultiTrackTimeline(tl) {
    const timeline = tl || computePreviewTimeline();
    const totalDur = Math.max(0.1, timeline.totalDuration || 1);

    // 1. Track Ảnh / Video segments (with draggable manual mix dividers between slides)
    els.trackSlidesRow.innerHTML = "";
    if (!timeline.segments.length) {
      els.trackSlidesRow.innerHTML = `<span class="mt-empty">Chưa có ảnh</span>`;
    } else {
      const slotDurs = timeline.segments.map((seg, i) =>
        i < timeline.segments.length - 1
          ? Math.max(0.3, timeline.segments[i + 1].start - seg.start)
          : Math.max(0.3, seg.end - seg.start)
      );
      timeline.segments.forEach((seg, idx) => {
        const div = document.createElement("div");
        const slotDur = slotDurs[idx];
        const isVid = seg.slide.mediaType === "video";
        div.className = "mt-slide-seg " + (isVid ? "is-video" : "is-image") + (state.preview.time >= seg.start && state.preview.time < seg.end ? " active" : "");
        div.style.flex = `${Math.max(0.4, slotDur).toFixed(3)} 1 0%`;
        div.title = `${isVid ? "Video" : "Ảnh"} #${idx + 1}: ${seg.slide.name} (${seg.start.toFixed(1)}s - ${seg.end.toFixed(1)}s)`;
        div.textContent = `${isVid ? "🎬 " : ""}#${idx + 1} (${slotDur.toFixed(1)}s)`;
        div.addEventListener("click", () => {
          state.preview.time = seg.start + 0.02;
          syncAudioToPreview(state.preview.playing);
          drawPreviewFrame();
        });
        els.trackSlidesRow.appendChild(div);

        if (idx < timeline.segments.length - 1) {
          const handle = document.createElement("div");
          handle.className = "mt-slide-handle";
          handle.title = `Kéo chỉnh ranh giới Ảnh #${idx + 1} ↔ #${idx + 2} (Mix thủ công)`;
          handle.addEventListener("pointerdown", (e) => {
            e.stopPropagation();
            if (state.timingMode !== "per_slide") {
              timeline.segments.forEach((sSeg, k) => {
                state.slides[k].duration = Number(sSeg.duration.toFixed(2));
              });
              state.timingMode = "per_slide";
              els.timingModeToggle.querySelectorAll(".seg-btn").forEach((b) =>
                b.classList.toggle("active", b.dataset.mode === "per_slide")
              );
              els.autoDurationBox.classList.add("hidden");
              els.durationPresets.classList.add("hidden");
            }
            const startX = e.clientX;
            const origA = Math.max(0.5, Number(state.slides[idx].duration) || 3);
            const origB = Math.max(0.5, Number(state.slides[idx + 1].duration) || 3);
            const trackW = Math.max(120, els.trackSlidesRow.getBoundingClientRect().width);
            handle.setPointerCapture(e.pointerId);

            const onMove = (ev) => {
              const dx = ev.clientX - startX;
              const delta = (dx / trackW) * totalDur;
              const maxIncA = origB - 0.5;
              const maxDecA = -(origA - 0.5);
              const clamped = Math.max(maxDecA, Math.min(maxIncA, delta));
              state.slides[idx].duration = Number((origA + clamped).toFixed(2));
              state.slides[idx + 1].duration = Number((origB - clamped).toFixed(2));
              renderSlideList();
              updateSummary();
              drawPreviewFrame();
            };
            const onUp = () => {
              handle.removeEventListener("pointermove", onMove);
              handle.removeEventListener("pointerup", onUp);
              handle.removeEventListener("pointercancel", onUp);
            };
            handle.addEventListener("pointermove", onMove);
            handle.addEventListener("pointerup", onUp);
            handle.addEventListener("pointercancel", onUp);
          });
          els.trackSlidesRow.appendChild(handle);
        }
      });
    }

    // 2. Track Lyric cues
    els.trackLyricsRow.innerHTML = "";
    const cues = getActiveLyricCues(totalDur);
    if (!state.lyricsEnabled || !cues.length) {
      els.trackLyricsRow.innerHTML = `<span class="mt-empty">${cues.length ? "Đang tắt hiển thị Lyric" : "Chưa có Lyric"}</span>`;
    } else {
      cues.forEach((cue, idx) => {
        const left = Math.max(0, Math.min(98, (cue.start / totalDur) * 100));
        const width = Math.max(2, Math.min(100 - left, ((cue.end - cue.start) / totalDur) * 100));
        const pill = document.createElement("div");
        pill.className = "mt-lyric-cue" + (state.selectedLyricIdx === idx ? " active" : "");
        pill.style.left = `${left.toFixed(2)}%`;
        pill.style.width = `${width.toFixed(2)}%`;
        pill.textContent = cue.text;
        pill.title = `[${cue.start.toFixed(1)}s - ${cue.end.toFixed(1)}s] ${cue.text}`;
        pill.addEventListener("click", () => {
          state.selectedLyricIdx = idx;
          state.preview.time = cue.start + 0.05;
          syncAudioToPreview(state.preview.playing);
          drawPreviewFrame();
        });
        els.trackLyricsRow.appendChild(pill);
      });
    }

    // 3. Track Nhạc nền (Audio 1 + Audio 2) + beat markers
    els.trackAudioRow.innerHTML = "";
    const loadedTracks = ["audio1", "audio2"]
      .map((k) => getAudioTrackObj(k))
      .filter((tr) => Boolean(tr.data));
    if (!loadedTracks.length) {
      els.trackAudioRow.innerHTML = `<span class="mt-empty">Chưa chọn nhạc nền (Audio 1 / Audio 2)</span>`;
    } else {
      loadedTracks.forEach((tr) => {
        const b = getAudioTrimBounds(tr.key);
        const div = document.createElement("div");
        div.className = "mt-audio-seg";
        const isSrc = state.lyricSource === tr.key;
        const bpmTxt = isSrc && state.beatInfo && state.beatInfo.bpm ? ` • ${Math.round(state.beatInfo.bpm)} BPM` : "";
        const volTxt = tr.getMuted() ? "🔇 Mute" : `${Math.round(tr.getVolume() * 100)}%`;
        const srcBadge = isSrc ? "🎤 " : "";
        div.innerHTML = `<span>${srcBadge}${tr.label}: ${tr.data.name} (${formatMmSs(b.start)} → ${formatMmSs(b.end)}${bpmTxt})</span><span>${volTxt}</span>`;
        if (isSrc && state.beatInfo && Array.isArray(state.beatInfo.beatTimes)) {
          for (const bt of state.beatInfo.beatTimes) {
            if (bt > 0.05 && bt < totalDur - 0.05) {
              const tick = document.createElement("span");
              tick.className = "mt-beat-tick";
              tick.style.left = `${((bt / totalDur) * 100).toFixed(2)}%`;
              div.appendChild(tick);
            }
          }
        }
        els.trackAudioRow.appendChild(div);
      });
    }
  }

  function updateTrimPlayhead(absAudioSec, trackKey = "audio1") {
    const tr = getAudioTrackObj(trackKey);
    const b = getAudioTrimBounds(trackKey);
    if (!tr.trimPlayhead) return;
    if (!tr.data || b.audioDur <= 0) {
      tr.trimPlayhead.classList.add("hidden");
      return;
    }
    const pct = Math.max(0, Math.min(100, (absAudioSec / b.audioDur) * 100));
    tr.trimPlayhead.style.left = `${pct.toFixed(3)}%`;
    tr.trimPlayhead.classList.remove("hidden");
  }

  function syncVideoClipsToPreview(tl, shouldPlay) {
    if (!tl || !tl.segments.length) return;
    const t = state.preview.time;
    const activeSlides = new Set();
    tl.segments.forEach((seg) => {
      if (t >= seg.start && t <= seg.end && seg.slide.mediaType === "video" && seg.slide.videoEl) {
        activeSlides.add(seg.slide.uid);
        const vel = seg.slide.videoEl;
        const tStart = Math.max(0, Number(seg.slide.trimStart || 0));
        const tEnd = seg.slide.trimEnd != null ? Number(seg.slide.trimEnd) : (seg.slide.origDuration || seg.duration);
        const clipLen = Math.max(0.2, tEnd - tStart);
        const local = Math.max(0, t - seg.start);
        const target = tStart + (local % clipLen);
        vel.muted = !seg.slide.keepAudio || state.videoVolume <= 0.005;
        vel.volume = seg.slide.keepAudio ? Math.max(0, Math.min(1, state.videoVolume)) : 0;
        if (isFinite(vel.duration) && vel.duration > 0) {
          if (Math.abs(vel.currentTime - target) > (shouldPlay ? 0.35 : 0.06)) {
            vel.currentTime = Math.min(vel.duration - 0.04, target);
          }
        }
        if (shouldPlay && vel.paused) {
          vel.play().catch(() => {});
        } else if (!shouldPlay && !vel.paused) {
          vel.pause();
        }
      }
    });
    state.slides.forEach((sl) => {
      if (sl.videoEl && !activeSlides.has(sl.uid) && !sl.videoEl.paused) {
        sl.videoEl.pause();
      }
    });
  }

  function syncSingleAudioTrackToPreview(trackKey, shouldPlay) {
    const tr = getAudioTrackObj(trackKey);
    const ap = tr.playerEl;
    if (!tr.data || !ap || !ap.src) return;
    const b = getAudioTrimBounds(trackKey);
    const selDur = Math.max(0.2, b.selDur);
    const target = b.start + (state.preview.time % selDur);
    if (isFinite(ap.duration) && ap.duration > 0) {
      const clamped = Math.min(ap.duration - 0.05, Math.max(0, target));
      if (Math.abs(ap.currentTime - clamped) > 0.35) {
        ap.currentTime = clamped;
      }
      const baseVol = tr.getMuted() ? 0 : Math.max(0, Math.min(1.5, Number(tr.getVolume())));
      let effectiveVol = baseVol;
      if (state.audioFade && baseVol > 0) {
        const rel = state.preview.time % selDur;
        const rem = selDur - rel;
        const fadeD = Math.min(1.5, selDur * 0.25);
        effectiveVol = baseVol * Math.max(0.05, Math.min(1, rel / Math.max(0.05, fadeD), rem / Math.max(0.05, fadeD)));
      }
      if (typeof window.setAudioElementGain === "function") {
        window.setAudioElementGain(ap, effectiveVol);
      } else {
        ap.volume = Math.min(1.0, effectiveVol);
      }
      updateTrimPlayhead(clamped, trackKey);
    }
    if (shouldPlay && ap.paused) {
      ap.play().catch(() => {});
    } else if (!shouldPlay && !ap.paused && !tr.getDemoPlaying()) {
      ap.pause();
    }
  }

  function syncAudioToPreview(shouldPlay) {
    syncVideoClipsToPreview(computePreviewTimeline(), shouldPlay);
    syncSingleAudioTrackToPreview("audio1", shouldPlay);
    syncSingleAudioTrackToPreview("audio2", shouldPlay);
  }

  function tickPreview(ts) {
    if (!state.preview.playing) return;
    const tl = computePreviewTimeline();
    if (!tl.totalDuration) {
      stopPreview();
      return;
    }
    if (!state.preview.lastTs) state.preview.lastTs = ts;
    const dt = Math.min(0.1, (ts - state.preview.lastTs) / 1000);
    state.preview.lastTs = ts;
    state.preview.time += dt;
    if (state.preview.time >= tl.totalDuration) {
      state.preview.time = 0;
    }
    syncAudioToPreview(true);
    drawPreviewFrame();
    state.preview.rafId = requestAnimationFrame(tickPreview);
  }

  function startPreview() {
    if (!state.slides.length) return;
    state.preview.playing = true;
    state.preview.lastTs = 0;
    els.btnPlayPause.textContent = "❚❚";
    syncAudioToPreview(true);
    const primTrack = getAudioTrackObj(state.lyricSource).data
      ? getAudioTrackObj(state.lyricSource)
      : (state.audio ? getAudioTrackObj("audio1") : (state.audio2.data ? getAudioTrackObj("audio2") : null));
    ["audio1", "audio2"].forEach((k) => {
      const tr = getAudioTrackObj(k);
      if (tr.data && tr.playerEl && typeof window.ensureAudioAnalyser === "function") {
        if (tr.getVolume() > 1.0 || (state.visualizer && state.visualizer.waveformEnabled)) {
          window.ensureAudioAnalyser(tr.playerEl);
          window.setAudioElementGain(tr.playerEl, tr.getMuted() ? 0 : tr.getVolume());
        }
      }
    });
    if (primTrack && primTrack.data && primTrack.playerEl) {
      if (state.visualizer && state.visualizer.waveformEnabled && typeof window.ensureAudioAnalyser === "function") {
        window.ensureAudioAnalyser(primTrack.playerEl);
      }
      if (typeof window.startBeatVFX === "function") {
        window.__vfxStartOffsetSec = getAudioTrimBounds(primTrack.key).start;
        window.__vfxBeatTimes = (state.beatInfo && state.beatInfo.beatTimes) || [];
        window.__vfxGetPreviewTime = () => state.preview.time;
        window.startBeatVFX(primTrack.playerEl);
      }
    }
    state.preview.rafId = requestAnimationFrame(tickPreview);
  }

  function stopPreview() {
    state.preview.playing = false;
    els.btnPlayPause.textContent = "▶";
    syncAudioToPreview(false);
    if (typeof window.stopBeatVFX === "function") window.stopBeatVFX();
    if (state.preview.rafId) cancelAnimationFrame(state.preview.rafId);
    state.preview.rafId = null;
  }

  // ---- Outputs & Render Jobs ----
  async function loadOutputs(selectName = null) {
    const res = await fetch("/api/outputs");
    const data = await res.json();
    const list = data.outputs || [];
    els.outputCount.textContent = String(list.length);
    els.outputList.innerHTML = "";
    els.outputEmpty.classList.toggle("hidden", list.length > 0);

    if (selectName) {
      const target = list.find((o) => o.name === selectName);
      if (target) showVideoInPlayer(target);
    }
    if (els.btnQuickDownloadMp4) {
      const latest = list[0];
      if (latest) {
        els.btnQuickDownloadMp4.href = `${latest.url}?download=1`;
        els.btnQuickDownloadMp4.download = latest.name;
        els.btnQuickDownloadMp4.dataset.hasFile = "1";
      } else {
        els.btnQuickDownloadMp4.href = "#outputs";
        els.btnQuickDownloadMp4.removeAttribute("download");
        els.btnQuickDownloadMp4.dataset.hasFile = "0";
      }
    }

    for (const item of list) {
      const row = document.createElement("div");
      row.className = "output-item";
      row.innerHTML = `
        <div>
          <div class="output-item-name">${item.name}</div>
          <div class="output-item-sub">${formatBytes(item.sizeBytes)}</div>
        </div>
        <div class="output-item-btns">
          <button type="button" class="btn btn-secondary btn-sm btn-play-out">Xem</button>
          <a class="btn btn-primary btn-sm" href="${item.url}?download=1" download="${item.name}">Tải</a>
          <button type="button" class="btn btn-ghost btn-sm btn-del-out">Xóa</button>
        </div>
      `;
      row.querySelector(".btn-play-out").addEventListener("click", () => showVideoInPlayer(item));
      row.querySelector(".btn-del-out").addEventListener("click", async () => {
        await fetch(`/api/outputs/${encodeURIComponent(item.name)}`, { method: "DELETE" });
        loadOutputs();
      });
      els.outputList.appendChild(row);
    }
  }

  function showVideoInPlayer(item) {
    els.activeVideoBox.classList.remove("hidden");
    els.outputVideoPlayer.src = `${item.url}?t=${Date.now()}`;
    els.activeVideoMeta.textContent = `${item.name} (${formatBytes(item.sizeBytes)})`;
    els.btnDownloadActive.href = `${item.url}?download=1`;
    els.btnDownloadActive.download = item.name;
  }

  function switchTab(name) {
    const isPreview = name === "preview";
    els.tabPreview.classList.toggle("active", isPreview);
    els.tabOutput.classList.toggle("active", !isPreview);
    els.viewPreview.classList.toggle("hidden", !isPreview);
    els.viewOutput.classList.toggle("hidden", isPreview);
    if (!isPreview) stopPreview();
  }

  async function startRender() {
    showError("");
    if (!state.slides.length) {
      showError("Vui lòng thêm ít nhất 1 ảnh trước khi xuất video.");
      return;
    }

    els.btnRender.disabled = true;
    els.btnRender.classList.add("is-rendering");
    els.btnRender.style.setProperty("--btn-progress", "0%");
    els.btnRender.textContent = "Đang xuất video: 0%";
    els.btnCancelRender.classList.remove("hidden");
    els.progressBox.classList.remove("hidden");
    els.progressFill.style.width = "0%";
    els.progressText.textContent = "Đang khởi tạo...";
    els.progressEta.textContent = "";

    const payload = {
      slides: state.slides.map((s) => ({
        imageId: s.imageId,
        mediaType: s.mediaType || "image",
        trimStart: Number(s.trimStart || 0),
        trimEnd: s.trimEnd != null ? Number(s.trimEnd) : null,
        keepAudio: s.keepAudio !== false,
        photoEffect: s.photoEffect,
        transitionAfter: s.transitionAfter,
        duration: s.duration,
      })),
      timingMode: state.timingMode,
      totalDuration: Number(state.totalDuration) || 30,
      defaultPhotoEffect: state.defaultPhotoEffect,
      defaultTransition: state.defaultTransition,
      transitionDuration: Number(state.transitionDuration) || 0.6,
      aspectRatio: state.aspectRatio,
      layoutMode: state.layoutMode,
      colorFilter: state.colorFilter,
      filterIntensity: Number(state.filterIntensity),
      particles: state.particles,
      fps: Number(state.fps) || 30,
      introOutro: state.introOutro,
      pro_vfx: (els.proVfxSelect && els.proVfxSelect.value) || state.proVfx || "none",
      proVfxIntensity: state.proVfxIntensity != null ? Number(state.proVfxIntensity) : 80,
      beat_timestamps: (state.beatInfo && Array.isArray(state.beatInfo.beatTimes) && state.beatInfo.beatTimes.length)
        ? state.beatInfo.beatTimes
        : (Array.isArray(window.__vfxDetectedBeats) ? window.__vfxDetectedBeats : []),
      waveformEnabled: Boolean(state.visualizer && state.visualizer.waveformEnabled),
      vinylEnabled: Boolean(state.visualizer && state.visualizer.vinylEnabled),
      songTitle: (state.visualizer && state.visualizer.songTitle) || "",
      artistName: (state.visualizer && state.visualizer.artistName) || "",
      themedFrame: state.themedFrame || "none",
      blendOverlay: state.blendOverlay || "none",
      blendOverlayOpacity: Number(state.blendOverlayOpacity != null ? state.blendOverlayOpacity : 65),
      multiLineLyric: Boolean(state.multiLineLyric),
      textStylePreset: state.textStylePreset || "clean_shadow",
      songBadgeEnabled: Boolean(state.songBadge && state.songBadge.enabled),
      songBadgeTitle: (state.songBadge && state.songBadge.title) || "",
      songBadgeArtist: (state.songBadge && state.songBadge.artist) || "",
      song_badge_box: state.boxCustomized && state.boxCustomized.song_badge ? getExportNormalizedBox("song_badge") : null,
      audioId: state.audio ? state.audio.id : null,
      audioStartSec: Number(state.audioStartSec) || 0,
      audioEndSec: state.audioEndSec != null ? Number(state.audioEndSec) : null,
      audioVolume: Number(state.audioVolume),
      audio1Muted: Boolean(state.audio1Muted),
      audio2Id: state.audio2 && state.audio2.data ? state.audio2.data.id : null,
      audio2StartSec: Number(state.audio2 && state.audio2.startSec) || 0,
      audio2EndSec: state.audio2 && state.audio2.endSec != null ? Number(state.audio2.endSec) : null,
      audio2Volume: Number(state.audio2 ? state.audio2.volume : 0.5),
      audio2Muted: Boolean(state.audio2 && state.audio2.muted),
      lyricSource: state.lyricSource || "audio1",
      autoSyncDuration: Boolean(state.autoSyncDuration),
      videoVolume: Number(state.videoVolume),
      audioFade: Boolean(state.audioFade),
      lyricsEnabled: state.lyricsEnabled,
      lyricsText: state.lyricsText,
      lyricsCues: state.lyricCues,
      lyricsAnimation: state.lyricsAnimation,
      lyricsStyle: state.lyricsStyle,
      lyricsPosition: state.lyricsPosition,
      lyricsSize: state.lyricsSize,
      lyricsOffset: Number(state.lyricsOffset) || 0,
      lyricsStyleOverrides: {
        fontFamily: state.lyricCustom.fontFamily || undefined,
        fontItalic: Boolean(state.lyricCustom.fontItalic),
        fontScalePercent: state.lyricCustom.fontScalePercent,
        textColor: state.lyricCustom.textColor || undefined,
        strokeColor: state.lyricCustom.strokeEnabled === true
          ? (state.lyricCustom.strokeColor || "#000000")
          : (state.lyricCustom.strokeEnabled === false ? "none" : undefined),
        yPercent: state.lyricCustom.yPercent != null ? state.lyricCustom.yPercent : undefined,
      },
      lyric_box: state.boxCustomized && state.boxCustomized.lyric ? getExportNormalizedBox("lyric") : null,
      visualizer_box: state.boxCustomized && state.boxCustomized.visualizer ? getExportNormalizedBox("visualizer") : null,
      vinyl_box: state.boxCustomized && state.boxCustomized.vinyl ? getExportNormalizedBox("vinyl") : null,
      extraAspectRatios: Array.from(els.batchRatioChecks || [])
        .filter((cb) => cb.checked && cb.value !== state.aspectRatio)
        .map((cb) => cb.value),
      outputName: els.outputNameInput.value.trim(),
    };

    try {
      const res = await fetch("/api/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Không thể bắt đầu xuất video.");

      state.activeJobId = data.jobId;
      if (data.encoder) renderEncoderBadge(data.encoder);

      if (typeof window.EventSource === "function") {
        let settled = false;
        const es = new EventSource(`/api/render-progress?jobId=${encodeURIComponent(data.jobId)}`);
        state.progressEs = es;
        es.onmessage = async (ev) => {
          try {
            const job = JSON.parse(ev.data);
            await applyRenderJobUpdate(job);
            if (job.status === "done" || job.status === "error" || job.status === "cancelled") {
              settled = true;
              es.close();
              if (state.progressEs === es) state.progressEs = null;
            }
          } catch (_) {}
        };
        es.onerror = () => {
          es.close();
          if (state.progressEs === es) state.progressEs = null;
          if (!settled && state.activeJobId && !state.pollTimer) {
            state.pollTimer = setInterval(pollJobStatus, 450);
          }
        };
      } else {
        state.pollTimer = setInterval(pollJobStatus, 450);
      }
    } catch (err) {
      showError(err.message);
      resetRenderButtons();
    }
  }

  function renderEncoderBadge(enc) {
    if (!els.encoderBadge || !enc) return;
    els.encoderBadge.textContent = enc.label || enc.codec || "⚡ CPU Fast";
    els.encoderBadge.classList.toggle("is-gpu", Boolean(enc.isGpu));
  }

  async function applyRenderJobUpdate(job) {
    if (!job) return;
    if (job.encoder) renderEncoderBadge(job.encoder);
    const pctNum = Math.max(0, Math.min(100, Math.round(Number(job.progress || 0))));
    const etaTxt = job.etaSeconds != null ? `Còn khoảng ${Math.max(0, Math.round(Number(job.etaSeconds)))}s...` : "Đang xử lý...";

    els.progressFill.style.width = `${job.progress || 0}%`;
    els.progressText.textContent = `Đang xuất video: ${pctNum}% (${job.doneFrames}/${job.totalFrames} frames)`;
    els.progressEta.textContent = job.etaSeconds != null ? etaTxt : "";

    if (els.btnRender && els.btnRender.classList.contains("is-rendering")) {
      els.btnRender.style.setProperty("--btn-progress", `${pctNum}%`);
      els.btnRender.textContent = job.etaSeconds != null
        ? `Đang xuất video: ${pctNum}% (${etaTxt})`
        : `Đang xuất video: ${pctNum}%`;
    }

    if (job.status === "done") {
      if (state.pollTimer) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
      }
      state.activeJobId = null;
      els.progressFill.style.width = "100%";
      const batchCount = Array.isArray(job.outputs) ? job.outputs.length : 1;
      els.progressText.textContent = batchCount > 1
        ? `Hoàn tất ${batchCount} tỉ lệ! (${job.duration}s)`
        : `Hoàn tất! (${job.duration}s)`;
      els.progressEta.textContent = "";
      resetRenderButtons();
      await loadOutputs(job.outputName);
      switchTab("output");
    } else if (job.status === "error" || job.status === "cancelled") {
      if (state.pollTimer) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
      }
      state.activeJobId = null;
      showError(job.error || "Quá trình xuất đã dừng.");
      resetRenderButtons();
    }
  }

  async function pollJobStatus() {
    if (!state.activeJobId) return;
    try {
      const res = await fetch(`/api/jobs/${state.activeJobId}`);
      const job = await res.json();
      if (!res.ok) throw new Error(job.error || "Lỗi theo dõi tiến trình.");
      await applyRenderJobUpdate(job);
    } catch (err) {
      if (state.pollTimer) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
      }
      showError(err.message);
      resetRenderButtons();
    }
  }

  function resetRenderButtons() {
    if (state.progressEs) {
      try { state.progressEs.close(); } catch (_) {}
      state.progressEs = null;
    }
    els.btnRender.disabled = false;
    els.btnRender.classList.remove("is-rendering");
    els.btnRender.style.removeProperty("--btn-progress");
    els.btnRender.textContent = "🎬 Xuất Video MP4";
    els.btnCancelRender.classList.add("hidden");
  }

  async function init() {
    const [metaRes, wsRes] = await Promise.all([fetch("/api/meta"), fetch("/api/workspace-images")]);
    state.meta = await metaRes.json();
    if (state.meta && state.meta.videoEncoder) {
      renderEncoderBadge(state.meta.videoEncoder);
    }
    const wsData = await wsRes.json();
    if (wsData.images && wsData.images.length) {
      els.btnImportWorkspace.textContent = `Nạp ${wsData.images.length} ảnh từ E:\\video`;
    } else {
      els.btnImportWorkspace.classList.add("hidden");
    }

    function renderColorFilterUI() {
      const filters = state.meta.colorFilters || [];
      const categories = ["Tất cả", ...new Set(filters.map((f) => f.category))];

      // Category tabs
      els.filterCategoryTabs.innerHTML = "";
      for (const cat of categories) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-cat-btn" + (state.activeFilterCategory === cat ? " active" : "");
        btn.textContent = cat;
        btn.addEventListener("click", () => {
          state.activeFilterCategory = cat;
          renderColorFilterUI();
        });
        els.filterCategoryTabs.appendChild(btn);
      }

      // Filter pills for active category
      const visibleFilters = state.activeFilterCategory === "Tất cả"
        ? filters
        : filters.filter((f) => f.category === state.activeFilterCategory);
      els.colorFilterPills.innerHTML = "";
      for (const flt of visibleFilters) {
        const pill = document.createElement("button");
        pill.type = "button";
        pill.className = "filter-pill" + (state.colorFilter === flt.id ? " active" : "");
        pill.textContent = flt.name;
        pill.title = `${flt.category} • ${flt.cssFilter}`;
        pill.addEventListener("click", () => {
          state.colorFilter = flt.id;
          renderColorFilterUI();
          syncPresetAfterManualChange();
          drawPreviewFrame();
        });
        els.colorFilterPills.appendChild(pill);
      }

      // Grouped <optgroup> select
      const grouped = new Map();
      for (const flt of filters) {
        if (!grouped.has(flt.category)) grouped.set(flt.category, []);
        grouped.get(flt.category).push(flt);
      }
      els.colorFilterSelect.innerHTML = "";
      for (const [cat, items] of grouped.entries()) {
        const og = document.createElement("optgroup");
        og.label = cat;
        for (const flt of items) {
          const opt = document.createElement("option");
          opt.value = flt.id;
          opt.textContent = flt.name;
          opt.selected = flt.id === state.colorFilter;
          og.appendChild(opt);
        }
        els.colorFilterSelect.appendChild(og);
      }

      const activeFlt = filters.find((f) => f.id === state.colorFilter);
      els.activeFilterBadge.textContent = activeFlt ? activeFlt.name : state.colorFilter;
    }

    const LAYOUT_ICONS = {
      blur_bg_rounded: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="3" fill="currentColor" fill-opacity="0.16"/><rect x="6" y="4" width="16" height="20" rx="3" stroke="currentColor" stroke-width="1.6" fill="currentColor" fill-opacity="0.25"/></svg>`,
      full_fill_crop: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="2" fill="currentColor" fill-opacity="0.32" stroke="currentColor" stroke-width="1.6"/></svg>`,
      fit_black_bars: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="2" stroke="currentColor" stroke-width="1.4"/><rect x="4" y="7" width="20" height="14" fill="currentColor" fill-opacity="0.35"/></svg>`,
      polaroid_classic: `<svg viewBox="0 0 28 28" fill="none"><g transform="rotate(-4 14 14)"><rect x="6" y="3" width="16" height="22" rx="1.5" fill="currentColor" fill-opacity="0.85"/><rect x="8" y="5" width="12" height="12" fill="#0b0e14" fill-opacity="0.65"/></g></svg>`,
      gallery_white_border: `<svg viewBox="0 0 28 28" fill="none"><rect x="3" y="3" width="22" height="22" rx="1.5" stroke="currentColor" stroke-width="2.5"/><rect x="7" y="7" width="14" height="14" fill="currentColor" fill-opacity="0.3"/></svg>`,
      magazine_card: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="3" fill="currentColor" fill-opacity="0.12"/><rect x="6" y="4" width="16" height="20" rx="3" stroke="currentColor" stroke-width="1.5"/></svg>`,
      cinema_letterbox: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="2" stroke="currentColor" stroke-width="1.4"/><rect x="2" y="2" width="24" height="5" fill="currentColor" fill-opacity="0.7"/><rect x="2" y="21" width="24" height="5" fill="currentColor" fill-opacity="0.7"/></svg>`,
      film_strip_35mm: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="2" stroke="currentColor" stroke-width="1.4"/><rect x="7" y="4" width="14" height="20" fill="currentColor" fill-opacity="0.28"/><path d="M4 5v2M4 10v2M4 15v2M4 20v2M24 5v2M24 10v2M24 15v2M24 20v2" stroke="currentColor" stroke-width="2"/></svg>`,
      split_2_vertical: `<svg viewBox="0 0 28 28" fill="none"><rect x="3" y="3" width="22" height="10" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/><rect x="3" y="15" width="22" height="10" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/></svg>`,
      split_2_horizontal: `<svg viewBox="0 0 28 28" fill="none"><rect x="3" y="3" width="10" height="22" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/><rect x="15" y="3" width="10" height="22" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/></svg>`,
      grid_3_moments: `<svg viewBox="0 0 28 28" fill="none"><rect x="3" y="3" width="22" height="12" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/><rect x="3" y="17" width="10" height="8" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/><rect x="15" y="17" width="10" height="8" rx="1.5" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.3"/></svg>`,
      pip_mirror_blur: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="2" fill="currentColor" fill-opacity="0.22" stroke="currentColor" stroke-width="1.2"/><rect x="7" y="6" width="14" height="16" rx="2" fill="currentColor" fill-opacity="0.35" stroke="currentColor" stroke-width="1.5"/></svg>`,
      cover_art_mode: `<svg viewBox="0 0 28 28" fill="none"><rect x="2" y="2" width="24" height="24" rx="3" fill="currentColor" fill-opacity="0.14" stroke="currentColor" stroke-width="1.1"/><rect x="7" y="7" width="14" height="14" rx="3" fill="currentColor" fill-opacity="0.38" stroke="currentColor" stroke-width="1.6"/></svg>`,
    };

    function renderLayoutUI() {
      const layouts = state.meta.imageLayouts || [];
      const categories = ["Tất cả", ...new Set(layouts.map((l) => l.category))];

      els.layoutCategoryTabs.innerHTML = "";
      for (const cat of categories) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-cat-btn" + (state.activeLayoutCategory === cat ? " active" : "");
        btn.textContent = cat;
        btn.addEventListener("click", () => {
          state.activeLayoutCategory = cat;
          renderLayoutUI();
        });
        els.layoutCategoryTabs.appendChild(btn);
      }

      const visibleLayouts = state.activeLayoutCategory === "Tất cả"
        ? layouts
        : layouts.filter((l) => l.category === state.activeLayoutCategory);
      els.layoutCardsGrid.innerHTML = "";
      for (const lay of visibleLayouts) {
        const card = document.createElement("button");
        card.type = "button";
        card.className = "layout-card" + (state.layoutMode === lay.id ? " active" : "");
        card.title = lay.description;
        card.innerHTML = `${LAYOUT_ICONS[lay.id] || ""}<span title="${lay.name}">${lay.name}</span>`;
        card.addEventListener("click", () => {
          state.layoutMode = lay.id;
          renderLayoutUI();
          syncPresetAfterManualChange();
          drawPreviewFrame();
        });
        els.layoutCardsGrid.appendChild(card);
      }

      const grouped = new Map();
      for (const lay of layouts) {
        if (!grouped.has(lay.category)) grouped.set(lay.category, []);
        grouped.get(lay.category).push(lay);
      }
      els.layoutModeSelect.innerHTML = "";
      for (const [cat, items] of grouped.entries()) {
        const og = document.createElement("optgroup");
        og.label = cat;
        for (const lay of items) {
          const opt = document.createElement("option");
          opt.value = lay.id;
          opt.textContent = lay.name;
          opt.selected = lay.id === state.layoutMode;
          og.appendChild(opt);
        }
        els.layoutModeSelect.appendChild(og);
      }

      const activeLay = layouts.find((l) => l.id === state.layoutMode);
      els.activeLayoutBadge.textContent = activeLay ? activeLay.name : state.layoutMode;
      els.layoutDesc.textContent = activeLay ? activeLay.description : "";
    }

    const OVERLAPPING_PARTICLE_IDS = new Set([
      "vintage_film_dust",
      "warm_light_leaks",
      "vintage_dust",
      "film_dust",
      "light_leaks",
    ]);

    function renderParticleUI() {
      const rawEffects = state.meta.particleEffects || [];
      const effects = rawEffects.filter(
        (e) =>
          !OVERLAPPING_PARTICLE_IDS.has(e.id) &&
          !/bụi\s*&\s*vết\s*xước|ánh\s*nắng\s*rò\s*rỉ|light\s*leaks/i.test(e.name || "")
      );
      const categories = ["Tất cả", ...new Set(effects.map((e) => e.category))];
      if (!categories.includes(state.activeParticleCategory)) {
        state.activeParticleCategory = "Tất cả";
      }

      els.particleCategoryTabs.innerHTML = "";
      for (const cat of categories) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-cat-btn" + (state.activeParticleCategory === cat ? " active" : "");
        btn.textContent = cat;
        btn.addEventListener("click", () => {
          state.activeParticleCategory = cat;
          renderParticleUI();
        });
        els.particleCategoryTabs.appendChild(btn);
      }

      const visible = state.activeParticleCategory === "Tất cả"
        ? effects
        : effects.filter((e) => e.category === state.activeParticleCategory);
      els.particlePills.innerHTML = "";
      for (const eff of visible) {
        const pill = document.createElement("button");
        pill.type = "button";
        pill.className = "filter-pill" + (state.particles === eff.id ? " active" : "");
        pill.textContent = eff.name;
        pill.addEventListener("click", () => {
          state.particles = eff.id;
          renderParticleUI();
          syncPresetAfterManualChange();
          drawPreviewFrame();
        });
        els.particlePills.appendChild(pill);
      }

      const grouped = new Map();
      for (const eff of effects) {
        if (!grouped.has(eff.category)) grouped.set(eff.category, []);
        grouped.get(eff.category).push(eff);
      }
      els.particlesSelect.innerHTML = "";
      for (const [cat, items] of grouped.entries()) {
        const og = document.createElement("optgroup");
        og.label = cat;
        for (const eff of items) {
          const opt = document.createElement("option");
          opt.value = eff.id;
          opt.textContent = eff.name;
          opt.selected = eff.id === state.particles;
          og.appendChild(opt);
        }
        els.particlesSelect.appendChild(og);
      }

      const activeEff = rawEffects.find((e) => e.id === state.particles);
      els.activeParticleBadge.textContent = activeEff ? activeEff.name : state.particles;
    }

    function renderIntroOutroUI() {
      const list = state.meta.introOutroEffects || [];
      els.introOutroSelect.innerHTML = list
        .map((e) => `<option value="${e.id}" ${e.id === state.introOutro ? "selected" : ""}>${e.name}</option>`)
        .join("");
      const active = list.find((e) => e.id === state.introOutro);
      els.introOutroDesc.textContent = active ? active.description : "";
    }

    function renderThemedAndBlendUI() {
      if (els.themedFrameSelect) {
        const frames = state.meta.themedFrames || [];
        els.themedFrameSelect.innerHTML = frames
          .map((f) => `<option value="${f.id}" ${f.id === state.themedFrame ? "selected" : ""}>${f.name}</option>`)
          .join("");
        const actF = frames.find((f) => f.id === state.themedFrame);
        if (els.activeThemedFrameBadge) {
          els.activeThemedFrameBadge.textContent = actF ? actF.name.split(" (")[0] : state.themedFrame;
        }
      }
      if (els.blendOverlaySelect) {
        const overlays = state.meta.blendOverlays || [];
        els.blendOverlaySelect.innerHTML = overlays
          .map((o) => `<option value="${o.id}" ${o.id === state.blendOverlay ? "selected" : ""}>${o.name}</option>`)
          .join("");
        const actO = overlays.find((o) => o.id === state.blendOverlay);
        if (els.activeBlendOverlayBadge) {
          els.activeBlendOverlayBadge.textContent = actO ? actO.name.split(" (")[0] : state.blendOverlay;
        }
      }
      if (els.blendOverlayOpacityRange) {
        els.blendOverlayOpacityRange.value = String(state.blendOverlayOpacity != null ? state.blendOverlayOpacity : 65);
      }
      if (els.blendOverlayOpacityValue) {
        els.blendOverlayOpacityValue.textContent = `${Math.round(state.blendOverlayOpacity != null ? state.blendOverlayOpacity : 65)}%`;
      }
    }

    const PRESET_VISUALS = {
      preset_lofi_midnight: { icon: "☕", accent: "#f59e0b" },
      preset_spotify_modern: { icon: "🎵", accent: "#1ed760" },
      preset_acoustic_ballad: { icon: "💔", accent: "#fb7185" },
      preset_tiktok_remix: { icon: "⚡", accent: "#ec4899" },
      preset_retro_1998_vhs: { icon: "📼", accent: "#f97316" },
      preset_wong_kar_wai: { icon: "🎬", accent: "#0ea5e9" },
      preset_polaroid_diary: { icon: "📸", accent: "#f472b6" },
      preset_cyberpunk_night: { icon: "🌃", accent: "#a855f7" },
      preset_trinh_minimal: { icon: "📖", accent: "#eab308" },
      preset_film_strip_memory: { icon: "🎞️", accent: "#d97706" },
    };

    function matchesPresetSettings(preset) {
      if (!preset || !preset.settings) return false;
      const s = preset.settings;
      return (
        state.aspectRatio === s.aspectRatio &&
        state.layoutMode === s.layoutId &&
        state.colorFilter === s.colorFilterId &&
        Number(state.filterIntensity) === Number(s.filterIntensity) &&
        (state.themedFrame || "none") === (s.themedFrame || "none") &&
        (state.blendOverlay || "none") === (s.blendOverlay || "none") &&
        state.particles === s.particleId &&
        state.defaultPhotoEffect === (s.photoEffect || "auto_mix") &&
        state.defaultTransition === (s.transitionId || "cross_dissolve") &&
        (state.proVfx || "none") === (s.proVfx || "none") &&
        Number(state.fps) === Number(s.fps) &&
        ((state.lyricCustom && state.lyricCustom.fontFamily) || "") === (s.fontFamily || "") &&
        Boolean(state.lyricCustom && state.lyricCustom.fontItalic) === Boolean(s.fontItalic) &&
        state.lyricsStyle === (s.lyricStyleId || "modern_clean") &&
        state.lyricsAnimation === (s.lyricAnimationId || "karaoke_word_highlight") &&
        Boolean(state.multiLineLyric) === Boolean(s.multiLineLyric) &&
        (state.textStylePreset || "clean_shadow") === (s.textStylePreset || "clean_shadow") &&
        Boolean(state.visualizer && state.visualizer.waveformEnabled) === Boolean(s.waveformEnabled) &&
        Boolean(state.visualizer && state.visualizer.vinylEnabled) === Boolean(s.vinylEnabled) &&
        Boolean(state.songBadge && state.songBadge.enabled) === Boolean(s.songBadgeEnabled)
      );
    }

    function syncPresetAfterManualChange() {
      if (state.activePresetId === "custom") return;
      const presets = state.meta.quickPresets || [];
      const active = presets.find((p) => p.id === state.activePresetId);
      if (!matchesPresetSettings(active)) {
        state.activePresetId = "custom";
        renderQuickPresetsUI();
      }
    }

    function preloadFontAndRefresh(fontFam) {
      if (!fontFam) return;
      if (document.fonts && document.fonts.load) {
        document.fonts.load(`700 28px ${fontFam}`).then(() => drawPreviewFrame()).catch(() => {});
        if (state.lyricCustom && state.lyricCustom.fontItalic) {
          document.fonts.load(`italic 700 28px ${fontFam}`).then(() => drawPreviewFrame()).catch(() => {});
        }
      }
      fetch("/api/prepare-font", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fontFamily: fontFam }),
      }).catch(() => {});
    }

    function syncAllControlsAfterBatchApply() {
      els.aspectRatioSelect.value = state.aspectRatio;
      els.fpsSelect.value = String(state.fps);
      els.filterIntensityRange.value = String(state.filterIntensity);
      els.filterIntensityValue.textContent = `${state.filterIntensity}%`;
      if (els.defaultPhotoEffect) els.defaultPhotoEffect.value = state.defaultPhotoEffect;
      if (els.defaultTransition) els.defaultTransition.value = state.defaultTransition;
      if (els.transitionDurationInput) els.transitionDurationInput.value = String(state.transitionDuration);
      if (els.transitionDurationValue) els.transitionDurationValue.textContent = `${Number(state.transitionDuration).toFixed(2)}s`;

      if (els.proVfxSelect) {
        els.proVfxSelect.value = state.proVfx || "none";
        if (els.proVfxBadge) {
          const opt = els.proVfxSelect.options[els.proVfxSelect.selectedIndex];
          els.proVfxBadge.textContent = state.proVfx === "none" ? "Tắt" : (opt ? opt.text.split(" (")[0] : state.proVfx);
        }
        syncProVfxControlsUI();
        if (state.proVfx === "none" && typeof window.stopBeatVFX === "function") {
          window.stopBeatVFX();
        } else if ((state.preview.playing || state.audioDemoPlaying) && typeof window.startBeatVFX === "function") {
          window.__vfxBeatTimes = (state.beatInfo && state.beatInfo.beatTimes) || [];
          window.startBeatVFX(els.audioPreviewPlayer);
        }
      }

      renderLayoutUI();
      renderColorFilterUI();
      renderParticleUI();
      renderIntroOutroUI();
      renderThemedAndBlendUI();
      renderLyricControlsUI();
      syncLyricCustomInputsFromPreset();
      syncVisualizerInputs();
      renderQuickPresetsUI();
      renderSlideList();
      renderMultiTrackTimeline();
      updateSummary();
      if (typeof renderTransformBoxOverlay === "function") renderTransformBoxOverlay();
      drawPreviewFrame();
    }

    function applyQuickPreset(preset) {
      const s = preset.settings || {};
      state.activePresetId = preset.id;
      state.aspectRatio = s.aspectRatio || "9:16";
      state.layoutMode = s.layoutId || "blur_bg_rounded";
      state.colorFilter = s.colorFilterId || "original";
      state.filterIntensity = s.filterIntensity != null ? Number(s.filterIntensity) : 100;
      state.themedFrame = s.themedFrame || "none";
      state.blendOverlay = s.blendOverlay || "none";
      state.blendOverlayOpacity = s.blendOverlayOpacity != null ? Number(s.blendOverlayOpacity) : (state.blendOverlay === "none" ? 0 : 60);
      state.particles = s.particleId || "none";
      state.defaultPhotoEffect = s.photoEffect || "auto_mix";
      state.defaultTransition = s.transitionId || "cross_dissolve";
      state.transitionDuration = s.transitionDuration != null ? Number(s.transitionDuration) : 0.6;
      state.introOutro = s.introOutroId || "none";
      state.proVfx = s.proVfx || "none";
      state.proVfxIntensity = s.proVfxIntensity != null ? Number(s.proVfxIntensity) : 80;
      state.fps = Number(s.fps) || 30;

      // Sync slide motion & transitions to the preset cleanly
      state.slides.forEach((sl) => {
        sl.photoEffect = state.defaultPhotoEffect;
        sl.transitionAfter = "default";
      });

      // Lyric + Font + Surface style sync
      state.lyricsStyle = s.lyricStyleId || "modern_clean";
      state.lyricsAnimation = s.lyricAnimationId || "karaoke_word_highlight";
      state.lyricsPosition = s.lyricPositionId || "bottom_safe";
      state.multiLineLyric = Boolean(s.multiLineLyric);
      state.textStylePreset = s.textStylePreset || "clean_shadow";
      state.lyricCustom = {
        fontFamily: s.fontFamily || "",
        fontItalic: Boolean(s.fontItalic),
        fontScalePercent: 100,
        textColor: s.textColor || "",
        strokeEnabled: null,
        strokeColor: "",
        yPercent: null,
      };
      if (state.lyricCues.length || state.lyricsText.trim()) {
        state.lyricsEnabled = true;
        if (els.lyricsEnabledCheck) els.lyricsEnabledCheck.checked = true;
      }

      // Visualizer & Song Badge sync
      state.visualizer.waveformEnabled = Boolean(s.waveformEnabled);
      state.visualizer.vinylEnabled = Boolean(s.vinylEnabled);
      state.songBadge.enabled = Boolean(s.songBadgeEnabled);
      if (state.songBadge.enabled && !state.songBadge.title.trim()) {
        const srcTr = getAudioTrackObj(state.lyricSource || "audio1");
        const fallbackTitle = (state.visualizer.songTitle || (srcTr.data && srcTr.data.name) || "Now Playing").replace(/\.[^.]+$/, "");
        state.songBadge.title = fallbackTitle.slice(0, 48);
        if (!state.songBadge.artist.trim()) {
          state.songBadge.artist = state.visualizer.artistName || "Video Maker Studio";
        }
      }
      if ((state.visualizer.vinylEnabled || state.themedFrame === "spotify") && !state.visualizer.songTitle.trim()) {
        const srcTr = getAudioTrackObj(state.lyricSource || "audio1");
        if (srcTr.data && srcTr.data.name) {
          state.visualizer.songTitle = srcTr.data.name.replace(/\.[^.]+$/, "").slice(0, 48);
        }
      }

      // Apply preset transform box hints cleanly & reset non-hinted boxes to responsive defaults
      state.transformBoxes = {
        lyric: s.lyricBox ? { ...s.lyricBox } : null,
        visualizer: s.visualizerBox ? { ...s.visualizerBox } : null,
        vinyl: s.vinylBox ? { ...s.vinylBox } : null,
        song_badge: s.songBadgeBox ? { ...s.songBadgeBox } : null,
      };
      state.boxCustomized = {
        lyric: Boolean(s.lyricBox),
        visualizer: Boolean(s.visualizerBox),
        vinyl: Boolean(s.vinylBox),
        song_badge: Boolean(s.songBadgeBox),
      };

      // Reset category filters to show applied items clearly
      state.activeLayoutCategory = "Tất cả";
      state.activeFilterCategory = "Tất cả";
      state.activeParticleCategory = "Tất cả";

      syncAllControlsAfterBatchApply();
      preloadFontAndRefresh(state.lyricCustom.fontFamily);
    }

    function renderQuickPresetsUI() {
      const presets = state.meta.quickPresets || [];
      els.quickPresetsGrid.innerHTML = "";
      for (const preset of presets) {
        const vis = PRESET_VISUALS[preset.id] || { icon: preset.icon || "🎨", accent: preset.accent || "#4f8cff" };
        const iconChar = preset.icon || vis.icon;
        const accentCol = preset.accent || vis.accent;
        const s = preset.settings || {};
        const fontLabel = (s.fontFamily || "").split(",")[0].replace(/['"]/g, "") || "Mặc định";
        const card = document.createElement("button");
        card.type = "button";
        card.className = "preset-card" + (state.activePresetId === preset.id ? " active" : "");
        card.style.setProperty("--preset-accent", accentCol);
        card.title = preset.description;
        card.innerHTML = `
          <div class="preset-top">
            <span class="preset-icon">${iconChar}</span>
            <span class="preset-tag">${preset.tag}</span>
          </div>
          <div class="preset-name">${preset.name}</div>
          <div class="preset-meta-line">${fontLabel} • ${s.aspectRatio || "9:16"} • ${s.fps || 30}fps</div>
        `;
        card.addEventListener("click", () => applyQuickPreset(preset));
        els.quickPresetsGrid.appendChild(card);
      }

      const active = presets.find((p) => p.id === state.activePresetId);
      if (active) {
        els.activePresetBadge.textContent = `${active.icon || "✨"} ${active.name}`;
        els.activePresetBadge.classList.add("is-preset");
        els.quickPresetDesc.textContent = active.description;
      } else {
        els.activePresetBadge.textContent = "Tùy chỉnh (Custom)";
        els.activePresetBadge.classList.remove("is-preset");
        els.quickPresetDesc.textContent = "Đang dùng cấu hình tự tùy chỉnh các thông số bên dưới.";
      }
    }

    els.defaultPhotoEffect.innerHTML = buildOptionList(state.meta.photoEffects, state.defaultPhotoEffect);
    els.defaultTransition.innerHTML = buildOptionList(state.meta.transitions, state.defaultTransition);
    renderColorFilterUI();
    renderLayoutUI();
    renderParticleUI();
    renderIntroOutroUI();
    renderThemedAndBlendUI();
    function syncKineticChipActive() {
      if (!els.kineticPresetChips) return;
      els.kineticPresetChips.querySelectorAll(".kinetic-chip").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.anim === state.lyricsAnimation);
      });
    }

    function renderLyricControlsUI() {
      const anims = state.meta.lyricAnimations || [];
      const groups = new Map();
      anims.forEach((a) => {
        const cat = a.category || "Hiệu ứng cơ bản";
        if (!groups.has(cat)) groups.set(cat, []);
        groups.get(cat).push(a);
      });
      els.lyricAnimationSelect.innerHTML = Array.from(groups.entries())
        .map(([cat, items]) => {
          const opts = items
            .map((a) => `<option value="${a.id}" ${a.id === state.lyricsAnimation ? "selected" : ""}>${a.name}</option>`)
            .join("");
          return `<optgroup label="${cat}">${opts}</optgroup>`;
        })
        .join("");
      const activeAnim = anims.find((a) => a.id === state.lyricsAnimation);
      els.lyricAnimDesc.textContent = activeAnim ? activeAnim.description : "";
      syncKineticChipActive();

      const styles = state.meta.lyricStyles || [];
      els.lyricStyleSelect.innerHTML = styles
        .map((s) => `<option value="${s.id}" ${s.id === state.lyricsStyle ? "selected" : ""}>${s.name}</option>`)
        .join("");

      const positions = state.meta.lyricPositions || [];
      els.lyricPositionSelect.innerHTML = positions
        .map((p) => `<option value="${p.id}" ${p.id === state.lyricsPosition ? "selected" : ""}>${p.name}</option>`)
        .join("");

      if (els.textStylePresetSelect) {
        const tsp = state.meta.textStylePresets || [];
        els.textStylePresetSelect.innerHTML = tsp
          .map((t) => `<option value="${t.id}" ${t.id === state.textStylePreset ? "selected" : ""}>${t.name}</option>`)
          .join("");
      }
      if (els.lyricDisplayModeToggle) {
        els.lyricDisplayModeToggle.querySelectorAll(".seg-btn").forEach((btn) => {
          const isMulti = btn.dataset.display === "multi_line";
          btn.classList.toggle("active", Boolean(state.multiLineLyric) === isMulti);
        });
      }
      if (els.songBadgeEnabledCheck) els.songBadgeEnabledCheck.checked = Boolean(state.songBadge && state.songBadge.enabled);
      if (els.songBadgeTitleInput) els.songBadgeTitleInput.value = (state.songBadge && state.songBadge.title) || "";
      if (els.songBadgeArtistInput) els.songBadgeArtistInput.value = (state.songBadge && state.songBadge.artist) || "";
    }

    renderLyricControlsUI();
    els.lyricSizeSelect.innerHTML = buildOptionList(state.meta.lyricSizes, state.lyricsSize);
    els.aspectRatioSelect.innerHTML = state.meta.aspectRatios
      .map((a) => `<option value="${a.id}" ${a.id === state.aspectRatio ? "selected" : ""}>${a.id} (${a.width}×${a.height})</option>`)
      .join("");
    renderQuickPresetsUI();

    function updateAiKeyBadge(cfg) {
      if (cfg) state.aiConfig = cfg;
      const c = state.aiConfig || {};
      const parts = [];
      if (c.hasGeminiKey) parts.push("Gemini ✓");
      if (c.hasOpenAIKey) parts.push("OpenAI ✓");
      if (parts.length) {
        els.aiKeyStatusBadge.textContent = parts.join(" · ") + " (.env)";
        els.aiKeyStatusBadge.style.color = "#86efac";
      } else {
        els.aiKeyStatusBadge.textContent = "Chưa cấu hình Key";
        els.aiKeyStatusBadge.style.color = "";
      }
    }

    function setAiStatus(msg, mode = "info") {
      if (!msg) {
        els.aiLyricStatus.className = "ai-status-bar hidden";
        els.aiLyricStatus.textContent = "";
        return;
      }
      els.aiLyricStatus.textContent = msg;
      els.aiLyricStatus.className = `ai-status-bar ${mode}`;
    }

    function syncLyricsToAudioTrim() {
      const srcKey = state.lyricSource || "audio1";
      const srcTrack = getAudioTrackObj(srcKey);
      const cuesPool = srcTrack.getFullCues();
      if (!cuesPool || !cuesPool.length) return;
      const b = getAudioTrimBounds(srcKey);
      const applyTrim = Boolean(
        !els.transcribeSelectionOnlyCheck || els.transcribeSelectionOnlyCheck.checked
      );
      const startOffset = srcTrack.data && applyTrim ? b.start : 0;
      const endLimit = srcTrack.data && applyTrim ? b.end : Math.max(b.videoDur, b.audioDur || b.videoDur);
      const shifted = [];
      for (const orig of cuesPool) {
        if (applyTrim && (orig.end <= startOffset + 0.05 || orig.start >= endLimit - 0.05)) continue;
        const st = Math.max(0, Number((orig.start - startOffset).toFixed(3)));
        const en = applyTrim
          ? Math.min(b.videoDur, Number((orig.end - startOffset).toFixed(3)))
          : Number((orig.end - startOffset).toFixed(3));
        if (en <= st + 0.1) continue;
        let words = undefined;
        if (Array.isArray(orig.words) && orig.words.length) {
          const wFiltered = orig.words
            .filter((w) => !applyTrim || (Number(w.end) > startOffset + 0.02 && Number(w.start) < endLimit - 0.02))
            .map((w) => ({
              word: w.word,
              start: Math.max(0, Number((Number(w.start) - startOffset).toFixed(3))),
              end: Math.max(0.05, Number((Number(w.end) - startOffset).toFixed(3))),
            }));
          if (wFiltered.length) words = wFiltered;
        }
        shifted.push({
          id: shifted.length + 1,
          start: st,
          end: en,
          text: orig.text,
          words,
        });
      }
      state.lyricCues = shifted;
      state.lyricsText = cuesToLrcText(shifted);
      els.lyricsTextInput.value = state.lyricsText;
      renderQuickLyricEditor();
      renderMultiTrackTimeline();
      drawPreviewFrame();
    }

    function applyAiSegments(segments, metaInfo = "", clipOffsetSec = 0, cacheOpts = null) {
      const targetKey = (cacheOpts && cacheOpts.trackKey) || state.lyricSource || "audio1";
      const srcTrack = getAudioTrackObj(targetKey);
      const offset = Number(clipOffsetSec) || 0;
      const absMapped = (segments || []).map((seg, idx) => {
        const st = Number(seg.startTime != null ? seg.startTime : seg.start || 0) + offset;
        const en = Math.max(st + 0.2, Number(seg.endTime != null ? seg.endTime : seg.end || st + 2.5) + offset);
        const absWords = Array.isArray(seg.words)
          ? seg.words.map((w) => ({
              word: w.word,
              start: Number((Number(w.start) + offset).toFixed(3)),
              end: Number((Number(w.end) + offset).toFixed(3)),
            }))
          : undefined;
        return {
          id: seg.id || idx + 1,
          start: st,
          end: en,
          text: String(seg.text || "").trim(),
          words: absWords,
        };
      }).filter((c) => c.text);

      srcTrack.setFullCues(absMapped);
      if (targetKey === (state.lyricSource || "audio1")) {
        state.lyricsEnabled = true;
        els.lyricsEnabledCheck.checked = true;
        syncLyricsToAudioTrim();
        const fromCache = cacheOpts && cacheOpts.cached;
        const cName = cacheOpts && cacheOpts.cacheFile ? ` [${cacheOpts.cacheFile}]` : "";
        const prefix = fromCache ? "⚡ Nạp từ cache .lrc" : "✅ Đã tạo & lưu .lrc toàn bài";
        setAiStatus(
          `${prefix} (${srcTrack.label}): ${state.lyricCues.length}/${absMapped.length} câu khớp đoạn cắt${cName}${metaInfo ? ` (${metaInfo})` : ""}.`,
          "success"
        );
      }
    }

    let isTranscribingLyric = false;

    async function handleAutoLyric(forceRegenerate = false, { silentIfNoKey = false, fromCheckbox = false } = {}) {
      if (isTranscribingLyric || state.aiTranscribing) return;

      const srcKey = state.lyricSource || "audio1";
      const srcTrack = getAudioTrackObj(srcKey);
      if (!srcTrack || !srcTrack.data || !srcTrack.data.id) {
        if (els.autoTranscribeAudioCheck) {
          els.autoTranscribeAudioCheck.checked = false;
        }
        const warnMsg = `⚠️ Vui lòng chọn file nhạc cho ${srcTrack ? srcTrack.label : "Audio"} (nguồn Lyric đang chọn) trước khi tạo Lyric AI.`;
        setAiStatus(warnMsg, "error");
        if (!silentIfNoKey || fromCheckbox) {
          showError(warnMsg);
        }
        return;
      }

      const inlineKey = els.aiApiKeyInput ? els.aiApiKeyInput.value.trim() : "";
      const hasAnyKey = Boolean(inlineKey || state.aiConfig.hasGeminiKey || state.aiConfig.hasOpenAIKey);
      if (!hasAnyKey && silentIfNoKey && !forceRegenerate) {
        setAiStatus(`Đã nạp ${srcTrack.label}. Chọn đoạn nhạc bên dưới, nhập API Key (⚙ Key AI) rồi bấm 'Tự tạo Lyric AI'.`, "info");
        return;
      }

      const b = getAudioTrimBounds(srcKey);
      const origBtnText = els.btnAiTranscribe ? els.btnAiTranscribe.textContent : "✨ Tự tạo Lyric AI";
      const origForceText = els.btnForceReTranscribe ? els.btnForceReTranscribe.textContent : "🔄 Tạo lại";

      isTranscribingLyric = true;
      state.aiTranscribing = true;
      showError("");

      if (els.btnAiTranscribe) {
        els.btnAiTranscribe.disabled = true;
        els.btnAiTranscribe.textContent = forceRegenerate ? "⏳ Đang tạo lại..." : "⏳ Đang bóc lời...";
      }
      if (els.btnForceReTranscribe) {
        els.btnForceReTranscribe.disabled = true;
        if (forceRegenerate) els.btnForceReTranscribe.textContent = "⏳ Đang xử lý...";
      }

      setAiStatus(
        forceRegenerate
          ? `⏳ Đang nghe lại toàn bộ ${srcTrack.label} & ghi đè cache .lrc...`
          : `⏳ Đang kiểm tra cache .lrc / nghe toàn bộ ${srcTrack.label}...`,
        "loading"
      );

      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 180000);

      try {
        const res = await fetch("/api/transcribe-audio", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          signal: controller.signal,
          body: JSON.stringify({
            lyricSource: srcKey,
            audioId: srcTrack.data.id,
            provider: els.aiProviderSelect.value,
            language: els.aiLanguageSelect.value,
            apiKey: inlineKey || undefined,
            forceRegenerate: Boolean(forceRegenerate),
            trimStart: b.start,
            trimEnd: b.end,
          }),
        });

        const rawText = await res.text();
        let data = null;
        if (rawText) {
          try {
            data = JSON.parse(rawText);
          } catch (_) {
            data = null;
          }
        }

        if (!res.ok) {
          const fallbackErr = `Server trả về lỗi HTTP ${res.status}${rawText ? `: ${rawText.slice(0, 140).replace(/\s+/g, " ").trim()}` : ""}`;
          const errMsg = (data && data.error) ? data.error : fallbackErr;
          setAiStatus(`❌ ${errMsg}`, "error");
          if (/KEY/i.test(errMsg) && els.aiConfigBox) {
            els.aiConfigBox.classList.remove("hidden");
          }
          return;
        }

        if (!data || typeof data !== "object") {
          setAiStatus("❌ Phản hồi từ server không đúng định dạng JSON.", "error");
          return;
        }

        const segs = data.fullSegments || data.segments;
        if (!segs || !segs.length) {
          setAiStatus("⚠️ Không nghe thấy lời hát rõ ràng trong bài hát này.", "error");
          return;
        }
        applyAiSegments(segs, data.model || data.provider || "", 0, {
          cached: Boolean(data.cached),
          cacheFile: data.cacheFile || "",
          trackKey: srcKey,
        });
      } catch (err) {
        if (err && err.name === "AbortError") {
          setAiStatus("⏱️ Quá thời gian chờ 180 giây — đã tự hủy yêu cầu. Hãy thử lại hoặc chọn đoạn nhạc ngắn hơn.", "error");
        } else {
          setAiStatus(`❌ Lỗi kết nối: ${err && err.message ? err.message : String(err)}`, "error");
        }
      } finally {
        clearTimeout(timeoutId);
        isTranscribingLyric = false;
        state.aiTranscribing = false;
        if (els.btnAiTranscribe) {
          els.btnAiTranscribe.disabled = false;
          els.btnAiTranscribe.textContent = origBtnText;
        }
        if (els.btnForceReTranscribe) {
          els.btnForceReTranscribe.disabled = false;
          els.btnForceReTranscribe.textContent = origForceText;
        }
      }
    }

    function runAiTranscribe({ silentIfNoKey = false, forceRegenerate = false } = {}) {
      return handleAutoLyric(Boolean(forceRegenerate), { silentIfNoKey: Boolean(silentIfNoKey) });
    }

    updateAiKeyBadge(state.meta.aiConfig);

    // 4-Tab Right Studio Switcher
    function switchSettingsTab(tabKey) {
      if (!els.settingsTabs) return;
      els.settingsTabs.querySelectorAll(".settings-tab").forEach((b) =>
        b.classList.toggle("active", b.dataset.tab === tabKey)
      );
      document.querySelectorAll(".settings-tab-panel").forEach((p) =>
        p.classList.toggle("hidden", p.dataset.tabPanel !== tabKey)
      );
      if (tabKey === "audio") renderAudioTrimmerUI();
    }
    if (els.settingsTabs) {
      els.settingsTabs.querySelectorAll(".settings-tab").forEach((btn) => {
        btn.addEventListener("click", () => switchSettingsTab(btn.dataset.tab));
      });
    }
    if (els.btnQuickDownloadMp4) {
      els.btnQuickDownloadMp4.addEventListener("click", (e) => {
        if (els.btnQuickDownloadMp4.dataset.hasFile !== "1") {
          e.preventDefault();
          switchTab("output");
        }
      });
    }
    if (els.videoVolumeRange) {
      els.videoVolumeRange.addEventListener("input", () => {
        const pct = Math.max(0, Math.min(150, Number(els.videoVolumeRange.value) || 0));
        state.videoVolume = pct / 100;
        els.videoVolumeValue.textContent = `${pct}%`;
        syncVideoClipsToPreview(computePreviewTimeline(), state.preview.playing);
      });
    }

    // Bind events
    els.btnAddImages.addEventListener("click", () => els.fileInputImages.click());
    els.dropZone.addEventListener("click", () => els.fileInputImages.click());
    els.fileInputImages.addEventListener("change", (e) => {
      uploadImageFiles(e.target.files);
      e.target.value = "";
    });
    els.dropZone.addEventListener("dragover", (e) => { e.preventDefault(); els.dropZone.classList.add("dragover"); });
    els.dropZone.addEventListener("dragleave", () => els.dropZone.classList.remove("dragover"));
    els.dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      els.dropZone.classList.remove("dragover");
      uploadImageFiles(e.dataTransfer.files);
    });

    els.btnImportWorkspace.addEventListener("click", importWorkspaceImages);
    els.btnClearSlides.addEventListener("click", () => {
      stopPreview();
      state.slides.forEach((s) => {
        if (s.videoEl) {
          s.videoEl.pause();
          s.videoEl.removeAttribute("src");
        }
      });
      state.slides = [];
      state.preview.time = 0;
      renderSlideList();
      updateSummary();
      drawPreviewFrame();
    });

    els.tabPreview.addEventListener("click", () => switchTab("preview"));
    els.tabOutput.addEventListener("click", () => switchTab("output"));

    els.btnPlayPause.addEventListener("click", () => {
      if (state.preview.playing) stopPreview();
      else startPreview();
    });

    els.timelineScrubber.addEventListener("input", (e) => {
      const tl = computePreviewTimeline();
      state.preview.time = (Number(e.target.value) / 1000) * tl.totalDuration;
      syncAudioToPreview(state.preview.playing);
      drawPreviewFrame();
    });

    function setTimingMode(mode) {
      state.timingMode = mode === "per_slide" ? "per_slide" : "auto";
      els.timingModeToggle.querySelectorAll(".seg-btn").forEach((b) =>
        b.classList.toggle("active", b.dataset.mode === state.timingMode)
      );
      els.autoDurationBox.classList.toggle("hidden", state.timingMode !== "auto");
      els.durationPresets.classList.toggle("hidden", state.timingMode !== "auto");
      renderSlideList();
      updateSummary();
      renderAudioTrimmerUI();
      drawPreviewFrame();
    }

    function setAutoMixStatus(msg, mode = "info") {
      if (!msg) {
        els.autoMixStatus.className = "ai-status-bar hidden";
        els.autoMixStatus.textContent = "";
        return;
      }
      els.autoMixStatus.textContent = msg;
      els.autoMixStatus.className = `ai-status-bar ${mode}`;
    }

    els.timingModeToggle.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (btn.dataset.mode === "per_slide" && state.timingMode === "auto" && state.slides.length) {
          const tl = computePreviewTimeline();
          tl.segments.forEach((seg, idx) => {
            if (state.slides[idx]) state.slides[idx].duration = Number(seg.duration.toFixed(2));
          });
        }
        setTimingMode(btn.dataset.mode);
      });
    });

    if (els.btnResetEvenMix) {
      els.btnResetEvenMix.addEventListener("click", () => {
        state.beatInfo = { bpm: 0, beatTimes: [], cutTimes: [] };
        els.beatBpmBadge.classList.add("hidden");
        setAutoMixStatus("");
        setTimingMode("auto");
      });
    }

    els.btnAutoMixMusic.addEventListener("click", async () => {
      if (!state.slides.length) {
        setAutoMixStatus("⚠️ Vui lòng thêm ít nhất 1 ảnh trước khi Auto Mix.", "error");
        return;
      }
      const beatTrackKey = getAudioTrackObj(state.lyricSource).data ? state.lyricSource : (state.audio ? "audio1" : (state.audio2.data ? "audio2" : null));
      const beatTrack = beatTrackKey ? getAudioTrackObj(beatTrackKey) : null;
      if (!beatTrack || !beatTrack.data) {
        setAutoMixStatus("⚠️ Vui lòng chọn nhạc nền hoặc lấy nhạc từ link trước.", "error");
        return;
      }
      const b = getAudioTrimBounds(beatTrackKey);
      els.btnAutoMixMusic.disabled = true;
      setAutoMixStatus("⏳ Đang phân tích nhịp BPM & điểm chuyển ảnh khớp nhạc...", "loading");
      try {
        const res = await fetch("/api/analyze-beats", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            audioId: beatTrack.data.id,
            startSec: b.start,
            endSec: b.end,
            numSlides: state.slides.length,
            transitionDuration: Number(state.transitionDuration) || 0.6,
            density: els.beatDensitySelect.value,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          setAutoMixStatus(`❌ ${data.error || "Không phân tích được nhịp nhạc."}`, "error");
          return;
        }
        state.beatInfo = {
          bpm: data.bpm || 120,
          beatTimes: data.beatTimes || [],
          cutTimes: data.cutTimes || [],
        };
        els.beatBpmBadge.textContent = `${Math.round(state.beatInfo.bpm)} BPM`;
        els.beatBpmBadge.classList.remove("hidden");

        state.slides.forEach((s, idx) => {
          if (data.slideDurations && data.slideDurations[idx] != null) {
            s.duration = Number(data.slideDurations[idx]);
          }
          if (els.autoMixEffectsCheck.checked) {
            if (data.suggestedEffects && data.suggestedEffects[idx]) {
              s.photoEffect = data.suggestedEffects[idx];
            }
            if (idx < state.slides.length - 1 && data.suggestedTransitions && data.suggestedTransitions[idx]) {
              s.transitionAfter = data.suggestedTransitions[idx];
            }
          }
        });

        setTimingMode("per_slide");
        syncLyricsToAudioTrim();
        setAutoMixStatus(
          `✅ Đã Auto Mix ${state.slides.length} ảnh khớp nhịp ${Math.round(state.beatInfo.bpm)} BPM (${state.beatInfo.beatTimes.length} phách). Kéo vạch trên Track Ảnh để tinh chỉnh thủ công nếu muốn!`,
          "success"
        );
      } catch (err) {
        setAutoMixStatus(`❌ Lỗi kết nối: ${err.message}`, "error");
      } finally {
        els.btnAutoMixMusic.disabled = false;
      }
    });

    function stopTapSlideMix() {
      state.tapSlideMix.active = false;
      els.tapMixSlidesBox.classList.add("hidden");
      els.btnTapMixSlides.textContent = "🥁 Tap nhịp đổi ảnh";
      stopPreview();
    }

    function updateTapSlideMixHint() {
      const idx = state.tapSlideMix.stamps.length + 1;
      const total = state.slides.length;
      if (idx >= total) {
        stopTapSlideMix();
        setAutoMixStatus("✅ Đã Tap xong nhịp đổi ảnh thủ công cho tất cả ảnh!", "success");
        return;
      }
      els.tapMixSlidesHint.textContent = `Đang xem Ảnh #${idx}/${total} → Bấm nút dưới (hoặc phím N) đúng nhịp để sang Ảnh #${idx + 1}`;
    }

    function stampNextSlideBeat() {
      if (!state.tapSlideMix.active) return;
      const curTime = state.preview.time;
      const prevTime = state.tapSlideMix.stamps.length
        ? state.tapSlideMix.stamps[state.tapSlideMix.stamps.length - 1]
        : 0;
      const slotDur = Math.max(0.5, Number((curTime - prevTime).toFixed(2)));
      const slideIdx = state.tapSlideMix.stamps.length;
      if (state.slides[slideIdx]) {
        state.slides[slideIdx].duration = slotDur;
      }
      state.tapSlideMix.stamps.push(curTime);
      setTimingMode("per_slide");
      updateTapSlideMixHint();
    }

    els.btnTapMixSlides.addEventListener("click", () => {
      if (state.tapSlideMix.active) {
        stopTapSlideMix();
        return;
      }
      if (state.slides.length < 2) {
        setAutoMixStatus("⚠️ Cần ít nhất 2 ảnh để Tap nhịp đổi ảnh.", "error");
        return;
      }
      setAutoMixStatus("");
      state.tapSlideMix = { active: true, stamps: [] };
      els.tapMixSlidesBox.classList.remove("hidden");
      els.btnTapMixSlides.textContent = "⏹ Dừng Tap ảnh";
      setTimingMode("per_slide");
      state.preview.time = 0;
      startPreview();
      updateTapSlideMixHint();
    });

    els.btnStampSlideBeat.addEventListener("click", stampNextSlideBeat);
    document.addEventListener("keydown", (e) => {
      if (!state.tapSlideMix.active) return;
      if (e.target && (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT" || e.target.tagName === "SELECT")) return;
      if (e.code === "KeyN") {
        e.preventDefault();
        stampNextSlideBeat();
      }
    });

    els.totalDurationInput.addEventListener("input", () => {
      state.totalDuration = Math.max(0.5, Number(els.totalDurationInput.value) || 30);
      if (state.autoSyncDuration) {
        state.autoSyncDuration = false;
        if (els.autoSyncDurationCheck) els.autoSyncDurationCheck.checked = false;
        updateAutoSyncBadge(null);
      }
      renderSlideList();
      updateSummary();
      renderAudioTrimmerUI();
      syncLyricsToAudioTrim();
      drawPreviewFrame();
    });

    els.durationPresets.querySelectorAll(".chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.totalDuration = Number(chip.dataset.sec);
        els.totalDurationInput.value = String(state.totalDuration);
        if (state.autoSyncDuration) {
          state.autoSyncDuration = false;
          if (els.autoSyncDurationCheck) els.autoSyncDurationCheck.checked = false;
          updateAutoSyncBadge(null);
        }
        renderSlideList();
        updateSummary();
        renderAudioTrimmerUI();
        syncLyricsToAudioTrim();
        drawPreviewFrame();
      });
    });

    if (els.autoSyncDurationBadge) {
      els.autoSyncDurationBadge.addEventListener("click", () => switchSettingsTab("audio"));
    }

    els.defaultPhotoEffect.addEventListener("change", () => {
      state.defaultPhotoEffect = els.defaultPhotoEffect.value;
      syncPresetAfterManualChange();
    });
    els.defaultTransition.addEventListener("change", () => {
      state.defaultTransition = els.defaultTransition.value;
      syncPresetAfterManualChange();
      updateSummary();
      drawPreviewFrame();
    });

    function syncProVfxControlsUI() {
      const val = Math.max(0, Math.min(150, state.proVfxIntensity != null ? Number(state.proVfxIntensity) : 80));
      state.proVfxIntensity = val;
      if (els.proVfxIntensityRange) els.proVfxIntensityRange.value = String(val);
      if (els.proVfxIntensityValue) els.proVfxIntensityValue.textContent = `${Math.round(val)}%`;
      if (els.proVfxIntensityWrap) {
        els.proVfxIntensityWrap.classList.toggle("hidden", !state.proVfx || state.proVfx === "none");
      }
    }
    syncProVfxControlsUI();

    if (els.proVfxIntensityRange) {
      els.proVfxIntensityRange.addEventListener("input", () => {
        const val = Math.max(0, Math.min(150, Number(els.proVfxIntensityRange.value) || 0));
        state.proVfxIntensity = val;
        if (els.proVfxIntensityValue) els.proVfxIntensityValue.textContent = `${Math.round(val)}%`;
        syncPresetAfterManualChange();
      });
    }

    if (els.proVfxSelect) {
      els.proVfxSelect.addEventListener("change", () => {
        state.proVfx = els.proVfxSelect.value;
        if (els.proVfxBadge) {
          const opt = els.proVfxSelect.options[els.proVfxSelect.selectedIndex];
          els.proVfxBadge.textContent = state.proVfx === "none" ? "Tắt" : (opt ? opt.text.split(" (")[0] : state.proVfx);
        }
        syncProVfxControlsUI();
        syncPresetAfterManualChange();
        if (state.proVfx === "none") {
          if (typeof window.stopBeatVFX === "function") window.stopBeatVFX();
        } else if ((state.preview.playing || state.audioDemoPlaying) && typeof window.startBeatVFX === "function") {
          window.__vfxBeatTimes = (state.beatInfo && state.beatInfo.beatTimes) || [];
          window.startBeatVFX(els.audioPreviewPlayer);
        }
      });
    }

    els.btnApplyPhotoEffectAll.addEventListener("click", () => {
      state.slides.forEach((s) => { s.photoEffect = state.defaultPhotoEffect; });
      renderSlideList();
      drawPreviewFrame();
    });
    els.btnApplyTransitionAll.addEventListener("click", () => {
      state.slides.forEach((s) => { s.transitionAfter = "default"; });
      renderSlideList();
      updateSummary();
      drawPreviewFrame();
    });

    els.transitionDurationInput.addEventListener("input", () => {
      state.transitionDuration = Math.max(0.2, Math.min(1.5, Number(els.transitionDurationInput.value) || 0.6));
      els.transitionDurationValue.textContent = `${state.transitionDuration.toFixed(2)}s`;
      renderSlideList();
      updateSummary();
      drawPreviewFrame();
    });

    els.aspectRatioSelect.addEventListener("change", () => {
      state.aspectRatio = els.aspectRatioSelect.value;
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.layoutModeSelect.addEventListener("change", () => {
      state.layoutMode = els.layoutModeSelect.value;
      const lay = (state.meta.imageLayouts || []).find((l) => l.id === state.layoutMode);
      if (lay && state.activeLayoutCategory !== "Tất cả") {
        state.activeLayoutCategory = lay.category;
      }
      renderLayoutUI();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.colorFilterSelect.addEventListener("change", () => {
      state.colorFilter = els.colorFilterSelect.value;
      const flt = (state.meta.colorFilters || []).find((f) => f.id === state.colorFilter);
      if (flt && state.activeFilterCategory !== "Tất cả") {
        state.activeFilterCategory = flt.category;
      }
      renderColorFilterUI();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.filterIntensityRange.addEventListener("input", () => {
      state.filterIntensity = Number(els.filterIntensityRange.value);
      els.filterIntensityValue.textContent = `${state.filterIntensity}%`;
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.particlesSelect.addEventListener("change", () => {
      state.particles = els.particlesSelect.value;
      const eff = (state.meta.particleEffects || []).find((e) => e.id === state.particles);
      if (eff && state.activeParticleCategory !== "Tất cả") {
        state.activeParticleCategory = eff.category;
      }
      renderParticleUI();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.fpsSelect.addEventListener("change", () => {
      state.fps = Number(els.fpsSelect.value) || 30;
      syncPresetAfterManualChange();
    });
    els.introOutroSelect.addEventListener("change", () => {
      state.introOutro = els.introOutroSelect.value;
      renderIntroOutroUI();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });

    // ---- Dual Audio (Audio 1 + Audio 2) + Lyric Source Selection ----
    function setTrackUrlStatus(trackKey, msg, mode = "info") {
      const tr = getAudioTrackObj(trackKey);
      if (!tr.urlStatus) return;
      if (!msg) {
        tr.urlStatus.className = "ai-status-bar hidden";
        tr.urlStatus.textContent = "";
        return;
      }
      tr.urlStatus.textContent = msg;
      tr.urlStatus.className = `ai-status-bar ${mode}`;
    }

    function updateMuteBtnUI(trackKey) {
      const tr = getAudioTrackObj(trackKey);
      if (!tr.muteBtn) return;
      const muted = tr.getMuted();
      tr.muteBtn.classList.toggle("is-muted", muted);
      tr.muteBtn.textContent = muted ? "🔇" : "🔊";
      tr.muteBtn.title = muted ? `Bật tiếng ${tr.label}` : `Tắt tiếng ${tr.label}`;
    }

    function updateLyricSourceUI() {
      const srcKey = state.lyricSource === "audio2" ? "audio2" : "audio1";
      if (els.lyricSourceAudio1) els.lyricSourceAudio1.checked = srcKey === "audio1";
      if (els.lyricSourceAudio2) els.lyricSourceAudio2.checked = srcKey === "audio2";
      if (els.audio1Card) els.audio1Card.classList.toggle("is-lyric-source", srcKey === "audio1");
      if (els.audio2Card) els.audio2Card.classList.toggle("is-lyric-source", srcKey === "audio2");
    }

    function stopAudioDemo(trackKey = null) {
      if (!trackKey) {
        stopAudioDemo("audio1");
        stopAudioDemo("audio2");
        return;
      }
      const tr = getAudioTrackObj(trackKey);
      tr.setDemoPlaying(false);
      const raf = tr.getDemoRafId();
      if (raf) {
        cancelAnimationFrame(raf);
        tr.setDemoRafId(null);
      }
      if (tr.btnPlaySel) tr.btnPlaySel.textContent = "▶ Nghe thử đoạn này";
      const ap = tr.playerEl;
      if (ap) {
        if (!ap.paused) ap.pause();
        if (typeof window.setAudioElementGain === "function") window.setAudioElementGain(ap, 1.0);
        else ap.volume = 1;
      }
      if (tr.trimPlayhead) tr.trimPlayhead.classList.add("hidden");
      if (typeof window.stopBeatVFX === "function" && !state.preview.playing && !state.audioDemoPlaying && !state.audio2.demoPlaying) {
        window.stopBeatVFX();
      }
    }

    function tickAudioDemo(trackKey) {
      const tr = getAudioTrackObj(trackKey);
      if (!tr.getDemoPlaying() || !tr.data) {
        stopAudioDemo(trackKey);
        return;
      }
      const ap = tr.playerEl;
      const b = getAudioTrimBounds(trackKey);
      const cur = ap.currentTime;
      updateTrimPlayhead(cur, trackKey);

      const baseVol = tr.getMuted() ? 0 : Math.max(0, Math.min(1.5, Number(tr.getVolume())));
      let eff = baseVol;
      if (state.audioFade && baseVol > 0) {
        const rel = Math.max(0, cur - b.start);
        const rem = Math.max(0, b.end - cur);
        const fadeD = Math.min(1.5, b.selDur * 0.25);
        eff = baseVol * Math.max(0.03, Math.min(1, rel / Math.max(0.05, fadeD), rem / Math.max(0.05, fadeD)));
      }
      if (typeof window.setAudioElementGain === "function") window.setAudioElementGain(ap, eff);
      else ap.volume = Math.min(1.0, eff);

      if (cur >= b.end - 0.04 || ap.ended) {
        if (tr.loopCheck && tr.loopCheck.checked) {
          ap.currentTime = b.start;
          ap.play().catch(() => {});
        } else {
          stopAudioDemo(trackKey);
          return;
        }
      }
      tr.setDemoRafId(requestAnimationFrame(() => tickAudioDemo(trackKey)));
    }

    function startAudioDemo(trackKey = "audio1") {
      const tr = getAudioTrackObj(trackKey);
      if (!tr.data || !tr.playerEl) return;
      if (state.preview.playing) stopPreview();
      stopAudioDemo(trackKey === "audio1" ? "audio2" : "audio1");
      const b = getAudioTrimBounds(trackKey);
      const ap = tr.playerEl;
      ap.currentTime = b.start;
      tr.setDemoPlaying(true);
      if (tr.btnPlaySel) tr.btnPlaySel.textContent = "⏸ Tạm dừng";
      if (typeof window.ensureAudioAnalyser === "function" && tr.getVolume() > 1.0) {
        window.ensureAudioAnalyser(ap);
      }
      ap.play().then(() => {
        if (state.visualizer && state.visualizer.waveformEnabled && typeof window.ensureAudioAnalyser === "function") {
          window.ensureAudioAnalyser(ap);
        }
        if (typeof window.startBeatVFX === "function") {
          window.__vfxStartOffsetSec = b.start;
          window.__vfxBeatTimes = (state.beatInfo && state.beatInfo.beatTimes) || [];
          window.__vfxGetPreviewTime = () => Math.max(0, (ap.currentTime || 0) - b.start);
          window.startBeatVFX(ap);
        }
        tr.setDemoRafId(requestAnimationFrame(() => tickAudioDemo(trackKey)));
      }).catch(() => {
        stopAudioDemo(trackKey);
      });
    }

    function applyAutoSyncVideoDuration() {
      const targetDur = getSyncedTargetVideoDuration();
      updateAutoSyncBadge(targetDur);
      if (!state.autoSyncDuration || targetDur == null) return;

      const prevTl = computePreviewTimeline();
      const prevDur = Math.max(0.2, prevTl.totalDuration || Number(state.totalDuration) || 30);
      state.totalDuration = targetDur;
      if (els.totalDurationInput && document.activeElement !== els.totalDurationInput) {
        els.totalDurationInput.value = targetDur.toFixed(2);
      }
      if (state.timingMode === "per_slide" && state.slides.length > 0 && Math.abs(prevDur - targetDur) > 0.02) {
        const scaleF = targetDur / prevDur;
        state.slides.forEach((s) => {
          s.duration = Math.max(0.5, Number(((Number(s.duration) || 3.0) * scaleF).toFixed(3)));
        });
      }
      renderSlideList();
      updateSummary();
      drawPreviewFrame();
    }

    function setTrackStartPosition(trackKey, newStart) {
      const tr = getAudioTrackObj(trackKey);
      const b = getAudioTrimBounds(trackKey);
      const selLen = Math.max(0.2, b.end - b.start);
      const clampedStart = Math.max(0, Math.min(Math.max(0, b.audioDur - selLen), Number(newStart) || 0));
      tr.setStart(clampedStart);
      tr.setEnd(Math.min(b.audioDur, clampedStart + selLen));
      renderAudioTrimmerUI(trackKey);
      applyAutoSyncVideoDuration();
      renderMultiTrackTimeline();
      if ((state.lyricSource || "audio1") === trackKey) {
        syncLyricsToAudioTrim();
      }
      if (tr.getDemoPlaying() && tr.playerEl) {
        tr.playerEl.currentTime = clampedStart;
      }
    }

    function setTrackStartEdge(trackKey, newStart) {
      const tr = getAudioTrackObj(trackKey);
      const b = getAudioTrimBounds(trackKey);
      const maxSt = Math.max(0, b.end - 0.2);
      const clampedStart = Math.max(0, Math.min(maxSt, Number(newStart) || 0));
      tr.setStart(Number(clampedStart.toFixed(3)));
      if (tr.getEnd() == null) tr.setEnd(b.end);
      renderAudioTrimmerUI(trackKey);
      applyAutoSyncVideoDuration();
      renderMultiTrackTimeline();
      if ((state.lyricSource || "audio1") === trackKey) {
        syncLyricsToAudioTrim();
      }
      if (tr.getDemoPlaying() && tr.playerEl && tr.playerEl.currentTime < clampedStart) {
        tr.playerEl.currentTime = clampedStart;
      }
    }

    function setTrackEndEdge(trackKey, newEnd) {
      const tr = getAudioTrackObj(trackKey);
      const b = getAudioTrimBounds(trackKey);
      const minEn = Math.min(b.audioDur, b.start + 0.2);
      const clampedEnd = Math.max(minEn, Math.min(b.audioDur, Number(newEnd) || b.end));
      tr.setEnd(Number(clampedEnd.toFixed(3)));
      renderAudioTrimmerUI(trackKey);
      applyAutoSyncVideoDuration();
      renderMultiTrackTimeline();
      if ((state.lyricSource || "audio1") === trackKey) {
        syncLyricsToAudioTrim();
      }
    }

    function applyLoadedAudioToTrack(trackKey, data, { forceAutoTranscribe = false } = {}) {
      stopAudioDemo(trackKey);
      const tr = getAudioTrackObj(trackKey);
      const otherKey = trackKey === "audio1" ? "audio2" : "audio1";
      const otherLoaded = Boolean(getAudioTrackObj(otherKey).data);
      const durNum = Math.max(0.2, Number(data.duration) || 0);

      tr.setData(data);
      tr.setStart(0);
      if (durNum > 0.2) {
        tr.setEnd(otherLoaded && state.autoSyncDuration ? Math.min(durNum, Number(state.totalDuration) || durNum) : Math.min(durNum, 600));
      } else {
        tr.setEnd(null);
      }
      tr.setDuration(durNum);
      tr.setPeaks(Array.isArray(data.peaks) ? data.peaks : []);
      if ((state.lyricSource || "audio1") === trackKey) {
        state.beatInfo = { bpm: 0, beatTimes: [], cutTimes: [] };
        if (els.beatBpmBadge) els.beatBpmBadge.classList.add("hidden");
      }
      if (tr.nameEl) tr.nameEl.textContent = data.name;
      if (tr.clearBtn) tr.clearBtn.classList.remove("hidden");
      if (tr.playerEl) {
        tr.playerEl.src = data.url;
        tr.playerEl.classList.remove("hidden");
      }
      renderAudioTrimmerUI(trackKey);
      applyAutoSyncVideoDuration();
      renderMultiTrackTimeline();

      if (data.cachedLyrics && Array.isArray(data.cachedLyrics.segments) && data.cachedLyrics.segments.length) {
        applyAiSegments(data.cachedLyrics.segments, "Cache .lrc", 0, {
          cached: true,
          cacheFile: data.cachedLyrics.cacheFile || "",
          trackKey,
        });
        return;
      }
      tr.setFullCues([]);
      if ((state.lyricSource || "audio1") === trackKey) {
        const shouldTranscribe = forceAutoTranscribe || (els.autoTranscribeAudioCheck && els.autoTranscribeAudioCheck.checked);
        if (shouldTranscribe) {
          runAiTranscribe({ silentIfNoKey: true });
        }
      }
    }

    function applyLoadedAudio(data, opts = {}) {
      applyLoadedAudioToTrack("audio1", data, opts);
    }

    function clearAudioTrack(trackKey) {
      stopAudioDemo(trackKey);
      const tr = getAudioTrackObj(trackKey);
      tr.setData(null);
      tr.setStart(0);
      tr.setEnd(null);
      tr.setDuration(0);
      tr.setPeaks([]);
      tr.setFullCues([]);
      if ((state.lyricSource || "audio1") === trackKey) {
        state.beatInfo = { bpm: 0, beatTimes: [], cutTimes: [] };
        if (els.beatBpmBadge) els.beatBpmBadge.classList.add("hidden");
        setAutoMixStatus("");
      }
      if (tr.nameEl) tr.nameEl.textContent = trackKey === "audio2" ? "Chưa chọn Audio 2" : "Không âm thanh";
      if (tr.clearBtn) tr.clearBtn.classList.add("hidden");
      if (tr.playerEl) {
        tr.playerEl.pause();
        tr.playerEl.removeAttribute("src");
        tr.playerEl.classList.add("hidden");
      }
      if (tr.trimmerBox) tr.trimmerBox.classList.add("hidden");
      setTrackUrlStatus(trackKey, "");
      applyAutoSyncVideoDuration();
      renderMultiTrackTimeline();
    }

    async function extractAudioUrlForTrack(trackKey) {
      const tr = getAudioTrackObj(trackKey);
      const url = (tr.urlInput && tr.urlInput.value ? tr.urlInput.value : "").trim();
      if (!url) {
        setTrackUrlStatus(trackKey, "⚠️ Vui lòng dán đường dẫn (URL) nhạc hoặc video.", "error");
        if (tr.urlInput) tr.urlInput.focus();
        return;
      }
      showError("");
      if (tr.extractBtn) tr.extractBtn.disabled = true;
      if (tr.addBtn) tr.addBtn.disabled = true;
      setTrackUrlStatus(trackKey, `⏳ Đang tải và tách âm thanh cho ${tr.label}...`, "loading");
      try {
        const res = await fetch("/api/extract-audio-url", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url }),
        });
        const data = await res.json();
        if (!res.ok) {
          setTrackUrlStatus(trackKey, `❌ ${data.error || "Không thể tách âm thanh từ đường dẫn này."}`, "error");
          return;
        }
        setTrackUrlStatus(trackKey, `✅ Đã tách âm thanh ${tr.label}: ${data.name}`, "success");
        applyLoadedAudioToTrack(trackKey, data, {
          forceAutoTranscribe: (state.lyricSource || "audio1") === trackKey,
        });
      } catch (err) {
        setTrackUrlStatus(trackKey, `❌ Lỗi kết nối: ${err.message}`, "error");
      } finally {
        if (tr.extractBtn) tr.extractBtn.disabled = false;
        if (tr.addBtn) tr.addBtn.disabled = false;
      }
    }

    function setupAudioTrackBindings(trackKey) {
      const tr = getAudioTrackObj(trackKey);
      if (tr.addBtn && tr.fileInput) {
        tr.addBtn.addEventListener("click", () => tr.fileInput.click());
      }
      if (tr.fileInput) {
        tr.fileInput.addEventListener("change", async (e) => {
          const file = e.target.files[0];
          e.target.value = "";
          if (!file) return;
          showError("");
          setTrackUrlStatus(trackKey, "");
          if (tr.addBtn) tr.addBtn.disabled = true;
          if (tr.nameEl) tr.nameEl.textContent = "Đang xử lý âm thanh...";
          try {
            const res = await fetch("/api/upload-audio", {
              method: "POST",
              headers: { "X-Filename": encodeURIComponent(file.name) },
              body: file,
            });
            const data = await res.json();
            if (!res.ok) {
              showError(data.error || "Không tải được nhạc.");
              if (tr.nameEl) tr.nameEl.textContent = tr.data ? tr.data.name : "Không âm thanh";
              return;
            }
            applyLoadedAudioToTrack(trackKey, data);
          } finally {
            if (tr.addBtn) tr.addBtn.disabled = false;
          }
        });
      }
      if (tr.extractBtn) {
        tr.extractBtn.addEventListener("click", () => extractAudioUrlForTrack(trackKey));
      }
      if (tr.urlInput) {
        tr.urlInput.addEventListener("keydown", (e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            extractAudioUrlForTrack(trackKey);
          }
        });
      }
      if (tr.clearBtn) {
        tr.clearBtn.addEventListener("click", () => clearAudioTrack(trackKey));
      }
      if (tr.btnPlaySel) {
        tr.btnPlaySel.addEventListener("click", () => {
          if (tr.getDemoPlaying()) stopAudioDemo(trackKey);
          else startAudioDemo(trackKey);
        });
      }
      if (tr.startRange) {
        tr.startRange.addEventListener("input", () => setTrackStartEdge(trackKey, tr.startRange.value));
      }
      if (tr.endRange) {
        tr.endRange.addEventListener("input", () => setTrackEndEdge(trackKey, tr.endRange.value));
      }
      if (tr.startSecInput) {
        const onStartNum = () => {
          const val = parseFloat(tr.startSecInput.value);
          if (Number.isFinite(val)) setTrackStartEdge(trackKey, val);
        };
        tr.startSecInput.addEventListener("change", onStartNum);
        tr.startSecInput.addEventListener("input", onStartNum);
      }
      if (tr.endSecInput) {
        const onEndNum = () => {
          const val = parseFloat(tr.endSecInput.value);
          if (Number.isFinite(val)) setTrackEndEdge(trackKey, val);
        };
        tr.endSecInput.addEventListener("change", onEndNum);
        tr.endSecInput.addEventListener("input", onEndNum);
      }
      if (tr.startMmSsInput) {
        tr.startMmSsInput.addEventListener("change", () => {
          const parsed = parseTimeInputToSec(tr.startMmSsInput.value);
          if (Number.isFinite(parsed)) setTrackStartEdge(trackKey, parsed);
          else renderAudioTrimmerUI(trackKey);
        });
      }
      if (tr.endMmSsInput) {
        tr.endMmSsInput.addEventListener("change", () => {
          const parsed = parseTimeInputToSec(tr.endMmSsInput.value);
          if (Number.isFinite(parsed)) setTrackEndEdge(trackKey, parsed);
          else renderAudioTrimmerUI(trackKey);
        });
      }
      if (tr.volRange) {
        tr.volRange.addEventListener("input", () => {
          const pct = Math.max(0, Math.min(150, Number(tr.volRange.value) || 0));
          tr.setVolume(pct / 100);
          if (tr.volValue) tr.volValue.textContent = `${pct}%`;
          if (pct > 0 && tr.getMuted()) {
            tr.setMuted(false);
            updateMuteBtnUI(trackKey);
          }
          if (tr.playerEl && pct > 100 && typeof window.ensureAudioAnalyser === "function") {
            window.ensureAudioAnalyser(tr.playerEl);
          }
          if (tr.playerEl && !tr.playerEl.paused) {
            const eff = tr.getMuted() ? 0 : tr.getVolume();
            if (typeof window.setAudioElementGain === "function") window.setAudioElementGain(tr.playerEl, eff);
            else tr.playerEl.volume = Math.min(1, eff);
          }
          applyAutoSyncVideoDuration();
          renderMultiTrackTimeline();
        });
      }
      if (tr.muteBtn) {
        tr.muteBtn.addEventListener("click", () => {
          tr.setMuted(!tr.getMuted());
          updateMuteBtnUI(trackKey);
          if (tr.playerEl && !tr.playerEl.paused) {
            const eff = tr.getMuted() ? 0 : tr.getVolume();
            if (typeof window.setAudioElementGain === "function") window.setAudioElementGain(tr.playerEl, eff);
            else tr.playerEl.volume = Math.min(1, eff);
          }
          applyAutoSyncVideoDuration();
          renderMultiTrackTimeline();
        });
      }
      if (tr.trimWindow && tr.waveformTrack) {
        let dragSt = null;
        tr.trimWindow.addEventListener("pointerdown", (e) => {
          e.stopPropagation();
          const b = getAudioTrimBounds(trackKey);
          if (b.audioDur <= 0.2) return;
          const edgeEl = e.target.closest(".trim-handle-edge");
          const mode = edgeEl ? edgeEl.dataset.edge : "move";
          if (mode === "move" && b.maxStart <= 0.05) return;
          tr.trimWindow.setPointerCapture(e.pointerId);
          dragSt = {
            pointerId: e.pointerId,
            mode,
            startX: e.clientX,
            origStart: b.start,
            origEnd: b.end,
            trackWidth: Math.max(100, tr.waveformTrack.getBoundingClientRect().width),
          };
        });
        tr.trimWindow.addEventListener("pointermove", (e) => {
          if (!dragSt || e.pointerId !== dragSt.pointerId) return;
          const b = getAudioTrimBounds(trackKey);
          const dx = e.clientX - dragSt.startX;
          const deltaSec = (dx / dragSt.trackWidth) * b.audioDur;
          if (dragSt.mode === "start") {
            setTrackStartEdge(trackKey, dragSt.origStart + deltaSec);
          } else if (dragSt.mode === "end") {
            setTrackEndEdge(trackKey, dragSt.origEnd + deltaSec);
          } else {
            setTrackStartPosition(trackKey, dragSt.origStart + deltaSec);
          }
        });
        const endDrag = (e) => {
          if (dragSt && e.pointerId === dragSt.pointerId) dragSt = null;
        };
        tr.trimWindow.addEventListener("pointerup", endDrag);
        tr.trimWindow.addEventListener("pointercancel", endDrag);
        tr.waveformTrack.addEventListener("click", (e) => {
          if (e.target === tr.trimWindow || tr.trimWindow.contains(e.target)) return;
          const rect = tr.waveformTrack.getBoundingClientRect();
          const b = getAudioTrimBounds(trackKey);
          if (!rect.width || b.maxStart <= 0.05) return;
          const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
          const clickSec = ratio * b.audioDur;
          setTrackStartPosition(trackKey, clickSec - b.selDur / 2);
        });
      }
      if (tr.playerEl) {
        tr.playerEl.addEventListener("loadedmetadata", () => {
          if (tr.data && (!tr.getDuration() || tr.getDuration() <= 0) && isFinite(tr.playerEl.duration)) {
            tr.setDuration(tr.playerEl.duration);
            if (tr.getEnd() == null) tr.setEnd(Math.min(tr.playerEl.duration, 600));
            renderAudioTrimmerUI(trackKey);
            applyAutoSyncVideoDuration();
          }
        });
        tr.playerEl.addEventListener("timeupdate", () => {
          if (!tr.data || tr.playerEl.paused) return;
          if (!state.preview.playing && state.slides.length && (state.lyricSource || "audio1") === trackKey) {
            const b = getAudioTrimBounds(trackKey);
            const rel = tr.getDemoPlaying()
              ? Math.max(0, tr.playerEl.currentTime - b.start)
              : tr.playerEl.currentTime;
            state.preview.time = Math.min(b.videoDur, rel);
            drawPreviewFrame();
          }
        });
      }
      updateMuteBtnUI(trackKey);
    }

    setupAudioTrackBindings("audio1");
    setupAudioTrackBindings("audio2");
    updateLyricSourceUI();

    [els.lyricSourceAudio1, els.lyricSourceAudio2].forEach((radioEl) => {
      if (!radioEl) return;
      radioEl.addEventListener("change", () => {
        if (!radioEl.checked) return;
        state.lyricSource = radioEl.value === "audio2" ? "audio2" : "audio1";
        updateLyricSourceUI();
        const tr = getAudioTrackObj(state.lyricSource);
        const fullC = tr.getFullCues();
        if (fullC && fullC.length) {
          syncLyricsToAudioTrim();
          setAiStatus(`🎤 Đã chuyển nguồn Lyric sang ${tr.label} (${state.lyricCues.length} câu khớp đoạn cắt).`, "info");
        } else if (tr.data && tr.data.cachedLyrics && Array.isArray(tr.data.cachedLyrics.segments) && tr.data.cachedLyrics.segments.length) {
          applyAiSegments(tr.data.cachedLyrics.segments, "Cache .lrc", 0, {
            cached: true,
            cacheFile: tr.data.cachedLyrics.cacheFile || "",
            trackKey: state.lyricSource,
          });
        } else {
          renderMultiTrackTimeline();
          if (tr.data) {
            setAiStatus(`🎤 Đã chọn ${tr.label} làm nguồn Lyric. Bấm "Tự động tạo Lyric bằng AI" để nhận diện lời.`, "info");
          }
        }
      });
    });

    if (els.autoSyncDurationCheck) {
      els.autoSyncDurationCheck.checked = Boolean(state.autoSyncDuration);
      els.autoSyncDurationCheck.addEventListener("change", () => {
        state.autoSyncDuration = Boolean(els.autoSyncDurationCheck.checked);
        renderAudioTrimmerUI();
        applyAutoSyncVideoDuration();
        renderMultiTrackTimeline();
      });
    }

    if (els.audioFadeCheck) {
      els.audioFadeCheck.addEventListener("change", () => {
        state.audioFade = els.audioFadeCheck.checked;
      });
    }

    els.btnToggleAiConfig.addEventListener("click", () => {
      els.aiConfigBox.classList.toggle("hidden");
    });

    els.btnSaveAiKey.addEventListener("click", async () => {
      const rawKey = els.aiApiKeyInput.value.trim();
      const prov = els.aiProviderSelect.value;
      const body = {};
      if (rawKey) {
        if (prov === "openai" || rawKey.startsWith("sk-")) {
          body.openaiApiKey = rawKey;
        } else {
          body.geminiApiKey = rawKey;
        }
      }
      if (prov !== "auto") {
        body.defaultProvider = prov;
      }
      els.btnSaveAiKey.disabled = true;
      try {
        const res = await fetch("/api/ai-config", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        const cfg = await res.json();
        updateAiKeyBadge(cfg);
        setAiStatus("✅ Đã lưu cấu hình API Key vào file .env.", "success");
      } catch (err) {
        setAiStatus(`❌ Không thể lưu .env: ${err.message}`, "error");
      } finally {
        els.btnSaveAiKey.disabled = false;
      }
    });

    if (els.btnAiTranscribe) {
      els.btnAiTranscribe.addEventListener("click", () => handleAutoLyric(false));
    }

    if (els.btnForceReTranscribe) {
      els.btnForceReTranscribe.addEventListener("click", () => handleAutoLyric(true));
    }

    if (els.autoTranscribeAudioCheck) {
      els.autoTranscribeAudioCheck.addEventListener("change", () => {
        if (els.autoTranscribeAudioCheck.checked) {
          handleAutoLyric(false, { fromCheckbox: true });
        }
      });
    }

    if (els.transcribeSelectionOnlyCheck) {
      els.transcribeSelectionOnlyCheck.addEventListener("change", () => {
        syncLyricsToAudioTrim();
      });
    }

    // ---- Quick Lyric Editor & Lyrics Events ----
    function cuesToLrcText(cues) {
      return cues.map((c) => `${formatLrcTs(c.start)} ${c.text}`).join("\n");
    }

    function renderQuickLyricEditor() {
      const cues = state.lyricCues || [];
      const emptyEl = document.getElementById("quickLyricEmpty");
      if (emptyEl) emptyEl.classList.toggle("hidden", cues.length > 0);
      if (els.quickLyricEditorList) els.quickLyricEditorList.classList.toggle("hidden", cues.length === 0);
      els.quickLyricEditorList.innerHTML = "";

      cues.forEach((cue, idx) => {
        const row = document.createElement("div");
        row.className = "quick-lyric-row";
        row.innerHTML = `
          <span class="ql-idx">${idx + 1}</span>
          <input type="number" class="ql-start" min="0" max="600" step="0.1" value="${cue.start.toFixed(2)}" title="Bắt đầu (giây)" />
          <input type="number" class="ql-end" min="0.1" max="600" step="0.1" value="${cue.end.toFixed(2)}" title="Kết thúc (giây)" />
          <input type="text" class="ql-text" value="${cue.text.replace(/"/g, "&quot;")}" />
          <button type="button" class="ql-btn ql-jump" title="Xem tại câu này">▶</button>
          <button type="button" class="ql-btn del ql-del" title="Xóa câu">✕</button>
        `;

        const inpStart = row.querySelector(".ql-start");
        const inpEnd = row.querySelector(".ql-end");
        const inpText = row.querySelector(".ql-text");

        inpStart.addEventListener("change", () => {
          cue.start = Math.max(0, Number(inpStart.value) || 0);
          if (cue.end <= cue.start + 0.2) {
            cue.end = Number((cue.start + 0.5).toFixed(2));
            inpEnd.value = cue.end.toFixed(2);
          }
          state.lyricsText = cuesToLrcText(state.lyricCues);
          els.lyricsTextInput.value = state.lyricsText;
          drawPreviewFrame();
        });

        inpEnd.addEventListener("change", () => {
          cue.end = Math.max(cue.start + 0.2, Number(inpEnd.value) || (cue.start + 1));
          inpEnd.value = cue.end.toFixed(2);
          drawPreviewFrame();
        });

        inpText.addEventListener("input", () => {
          cue.text = inpText.value;
          const tokens = cue.text.trim().split(/\s+/).filter(Boolean);
          if (Array.isArray(cue.words) && cue.words.length === tokens.length) {
            // Preserve AI word timestamps while updating corrected word spelling
            cue.words = cue.words.map((w, wi) => ({ ...w, word: tokens[wi] }));
          } else if (tokens.length > 0) {
            const span = Math.max(0.2, cue.end - cue.start);
            const step = span / tokens.length;
            cue.words = tokens.map((tok, wi) => ({
              word: tok,
              start: Number((cue.start + wi * step).toFixed(3)),
              end: Number((cue.start + (wi + 1) * step).toFixed(3)),
            }));
          }
          state.lyricsText = cuesToLrcText(state.lyricCues);
          els.lyricsTextInput.value = state.lyricsText;
          drawPreviewFrame();
        });

        row.querySelector(".ql-jump").addEventListener("click", () => {
          state.preview.time = cue.start + 0.05;
          syncAudioToPreview(state.preview.playing);
          drawPreviewFrame();
        });

        row.querySelector(".ql-del").addEventListener("click", () => {
          state.lyricCues.splice(idx, 1);
          state.lyricsText = cuesToLrcText(state.lyricCues);
          els.lyricsTextInput.value = state.lyricsText;
          renderQuickLyricEditor();
          drawPreviewFrame();
        });

        els.quickLyricEditorList.appendChild(row);
      });
    }

    function syncCuesFromText() {
      const tl = computePreviewTimeline();
      const totalDur = tl.totalDuration || Number(state.totalDuration) || 30;
      state.lyricCues = parseLyricsClient(state.lyricsText, totalDur);
      renderQuickLyricEditor();
    }

    els.btnAddLyricCue.addEventListener("click", () => {
      const last = state.lyricCues[state.lyricCues.length - 1];
      const st = last ? Number((last.end + 0.1).toFixed(2)) : 0.5;
      const en = Number((st + 3.0).toFixed(2));
      state.lyricCues.push({ start: st, end: en, text: "Câu hát mới" });
      state.lyricsEnabled = true;
      els.lyricsEnabledCheck.checked = true;
      state.lyricsText = cuesToLrcText(state.lyricCues);
      els.lyricsTextInput.value = state.lyricsText;
      renderQuickLyricEditor();
      drawPreviewFrame();
    });

    els.btnUploadLyrics.addEventListener("click", () => els.fileInputLyrics.click());
    els.fileInputLyrics.addEventListener("change", async (e) => {
      const file = e.target.files[0];
      e.target.value = "";
      if (!file) return;
      const text = await file.text();
      state.lyricsText = text;
      state.lyricsEnabled = true;
      els.lyricsTextInput.value = text;
      els.lyricsEnabledCheck.checked = true;
      const srcKey = state.lyricSource || "audio1";
      const srcTr = getAudioTrackObj(srcKey);
      const b = getAudioTrimBounds(srcKey);
      const parsed = parseLyricsClient(text, Math.max(b.audioDur, b.videoDur));
      if (srcTr.data && parsed.some((c) => c.start > 0.1)) {
        srcTr.setFullCues(parsed);
        syncLyricsToAudioTrim();
      } else {
        srcTr.setFullCues([]);
        syncCuesFromText();
      }
      drawPreviewFrame();
    });

    els.lyricsEnabledCheck.addEventListener("change", () => {
      state.lyricsEnabled = els.lyricsEnabledCheck.checked;
      drawPreviewFrame();
    });

    els.lyricsTextInput.addEventListener("input", () => {
      state.lyricsText = els.lyricsTextInput.value;
      if (state.lyricsText.trim() && !state.lyricsEnabled) {
        state.lyricsEnabled = true;
        els.lyricsEnabledCheck.checked = true;
      }
      syncCuesFromText();
      drawPreviewFrame();
    });

    els.lyricAnimationSelect.addEventListener("change", () => {
      state.lyricsAnimation = els.lyricAnimationSelect.value;
      const activeAnim = (state.meta.lyricAnimations || []).find((a) => a.id === state.lyricsAnimation);
      els.lyricAnimDesc.textContent = activeAnim ? activeAnim.description : "";
      syncKineticChipActive();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });

    if (els.kineticPresetChips) {
      els.kineticPresetChips.querySelectorAll(".kinetic-chip").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.lyricsAnimation = btn.dataset.anim;
          els.lyricAnimationSelect.value = state.lyricsAnimation;
          const activeAnim = (state.meta.lyricAnimations || []).find((a) => a.id === state.lyricsAnimation);
          els.lyricAnimDesc.textContent = activeAnim ? activeAnim.description : "";
          syncKineticChipActive();
          syncPresetAfterManualChange();
          drawPreviewFrame();
        });
      });
    }
    function syncLyricCustomInputsFromPreset() {
      const styleObj = (state.meta.lyricStyles || []).find((s) => s.id === state.lyricsStyle);
      const scfg = (styleObj && styleObj.config) || {};
      const posObj = (state.meta.lyricPositions || []).find((p) => p.id === state.lyricsPosition);
      const lc = state.lyricCustom;
      els.lyricFontSelect.value = lc.fontFamily || "";
      els.lyricFontSelect.style.fontFamily = lc.fontFamily || "";
      if (els.lyricFontItalicCheck) els.lyricFontItalicCheck.checked = Boolean(lc.fontItalic);
      els.lyricFontScaleRange.value = String(lc.fontScalePercent || 100);
      els.lyricFontScaleVal.textContent = `${lc.fontScalePercent || 100}%`;
      const dispColor = lc.textColor || scfg.textColor || "#FFFFFF";
      if (/^#[0-9a-fA-F]{6}$/.test(dispColor)) {
        els.lyricTextColorInput.value = dispColor;
      }
      els.lyricTextColorHex.textContent = lc.textColor ? lc.textColor.toUpperCase() : "Mặc định";

      const hasStroke = lc.strokeEnabled != null ? lc.strokeEnabled : Boolean(scfg.strokeColor);
      els.lyricStrokeEnabledCheck.checked = hasStroke;
      const dispStroke = lc.strokeColor || scfg.strokeColor || "#000000";
      if (/^#[0-9a-fA-F]{6}$/.test(dispStroke)) {
        els.lyricStrokeColorInput.value = dispStroke;
      }

      const yPct = lc.yPercent != null ? lc.yPercent : ((posObj && posObj.yPercent) || 76);
      els.lyricYPercentRange.value = String(yPct);
      els.lyricYPercentVal.textContent = `${yPct}%`;
      els.zoneBtns.forEach((btn) => {
        btn.classList.toggle("active", Number(btn.dataset.y) === Number(yPct));
      });
    }
    syncLyricCustomInputsFromPreset();

    els.lyricStyleSelect.addEventListener("change", () => {
      state.lyricsStyle = els.lyricStyleSelect.value;
      syncLyricCustomInputsFromPreset();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });
    els.lyricPositionSelect.addEventListener("change", () => {
      state.lyricsPosition = els.lyricPositionSelect.value;
      state.lyricCustom.yPercent = null;
      if (state.boxCustomized) state.boxCustomized.lyric = false;
      if (state.transformBoxes) state.transformBoxes.lyric = null;
      syncLyricCustomInputsFromPreset();
      drawPreviewFrame();
    });
    els.lyricSizeSelect.addEventListener("change", () => {
      state.lyricsSize = els.lyricSizeSelect.value;
      drawPreviewFrame();
    });
    els.lyricOffsetInput.addEventListener("input", () => {
      state.lyricsOffset = Number(els.lyricOffsetInput.value) || 0;
      drawPreviewFrame();
    });

    els.lyricFontSelect.addEventListener("change", () => {
      const fam = els.lyricFontSelect.value;
      state.lyricCustom.fontFamily = fam;
      els.lyricFontSelect.style.fontFamily = fam || "";
      syncPresetAfterManualChange();
      drawPreviewFrame();
      preloadFontAndRefresh(fam);
    });
    if (els.lyricFontItalicCheck) {
      els.lyricFontItalicCheck.addEventListener("change", () => {
        state.lyricCustom.fontItalic = Boolean(els.lyricFontItalicCheck.checked);
        syncPresetAfterManualChange();
        drawPreviewFrame();
        preloadFontAndRefresh(state.lyricCustom.fontFamily);
      });
    }

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => {
        if (state.lyricsEnabled) drawPreviewFrame();
      }).catch(() => {});
    }
    els.lyricFontScaleRange.addEventListener("input", () => {
      const val = Number(els.lyricFontScaleRange.value) || 100;
      state.lyricCustom.fontScalePercent = val;
      els.lyricFontScaleVal.textContent = `${val}%`;
      drawPreviewFrame();
    });
    els.lyricTextColorInput.addEventListener("input", () => {
      state.lyricCustom.textColor = els.lyricTextColorInput.value;
      els.lyricTextColorHex.textContent = state.lyricCustom.textColor.toUpperCase();
      drawPreviewFrame();
    });
    els.lyricStrokeColorInput.addEventListener("input", () => {
      state.lyricCustom.strokeColor = els.lyricStrokeColorInput.value;
      state.lyricCustom.strokeEnabled = true;
      els.lyricStrokeEnabledCheck.checked = true;
      drawPreviewFrame();
    });
    els.lyricStrokeEnabledCheck.addEventListener("change", () => {
      state.lyricCustom.strokeEnabled = els.lyricStrokeEnabledCheck.checked;
      drawPreviewFrame();
    });
    els.lyricYPercentRange.addEventListener("input", () => {
      const val = Math.max(10, Math.min(90, Number(els.lyricYPercentRange.value) || 76));
      state.lyricCustom.yPercent = val;
      if (state.boxCustomized && state.boxCustomized.lyric && state.transformBoxes && state.transformBoxes.lyric) {
        const lb = state.transformBoxes.lyric;
        lb.y = Math.max(0, Math.min(1 - lb.h, val / 100 - lb.h / 2));
      }
      els.lyricYPercentVal.textContent = `${val}%`;
      els.zoneBtns.forEach((btn) => btn.classList.toggle("active", Number(btn.dataset.y) === val));
      drawPreviewFrame();
    });
    els.zoneBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const pos = btn.dataset.pos;
        const y = Number(btn.dataset.y);
        state.lyricsPosition = pos;
        els.lyricPositionSelect.value = pos;
        state.lyricCustom.yPercent = y;
        if (state.boxCustomized) state.boxCustomized.lyric = false;
        if (state.transformBoxes) state.transformBoxes.lyric = null;
        syncLyricCustomInputsFromPreset();
        drawPreviewFrame();
      });
    });
    els.btnResetLyricCustom.addEventListener("click", () => {
      state.lyricCustom = {
        fontFamily: "",
        fontItalic: false,
        fontScalePercent: 100,
        textColor: "",
        strokeEnabled: null,
        strokeColor: "",
        yPercent: null,
      };
      if (state.boxCustomized) state.boxCustomized.lyric = false;
      if (state.transformBoxes) state.transformBoxes.lyric = null;
      syncLyricCustomInputsFromPreset();
      syncPresetAfterManualChange();
      drawPreviewFrame();
    });

    if (els.themedFrameSelect) {
      els.themedFrameSelect.addEventListener("change", () => {
        state.themedFrame = els.themedFrameSelect.value || "none";
        renderThemedAndBlendUI();
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.blendOverlaySelect) {
      els.blendOverlaySelect.addEventListener("change", () => {
        state.blendOverlay = els.blendOverlaySelect.value || "none";
        renderThemedAndBlendUI();
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.blendOverlayOpacityRange) {
      els.blendOverlayOpacityRange.addEventListener("input", () => {
        state.blendOverlayOpacity = Math.max(0, Math.min(100, Number(els.blendOverlayOpacityRange.value) || 0));
        if (els.blendOverlayOpacityValue) els.blendOverlayOpacityValue.textContent = `${Math.round(state.blendOverlayOpacity)}%`;
        drawPreviewFrame();
      });
    }
    if (els.lyricDisplayModeToggle) {
      els.lyricDisplayModeToggle.querySelectorAll(".seg-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          state.multiLineLyric = btn.dataset.display === "multi_line";
          renderLyricControlsUI();
          syncPresetAfterManualChange();
          drawPreviewFrame();
        });
      });
    }
    if (els.textStylePresetSelect) {
      els.textStylePresetSelect.addEventListener("change", () => {
        state.textStylePreset = els.textStylePresetSelect.value || "clean_shadow";
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.songBadgeEnabledCheck) {
      els.songBadgeEnabledCheck.addEventListener("change", () => {
        state.songBadge.enabled = els.songBadgeEnabledCheck.checked;
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.songBadgeTitleInput) {
      els.songBadgeTitleInput.addEventListener("input", () => {
        state.songBadge.title = els.songBadgeTitleInput.value;
        drawPreviewFrame();
      });
    }
    if (els.songBadgeArtistInput) {
      els.songBadgeArtistInput.addEventListener("input", () => {
        state.songBadge.artist = els.songBadgeArtistInput.value;
        drawPreviewFrame();
      });
    }

    els.btnAutoDistributeLyrics.addEventListener("click", () => {
      const rawVal = els.lyricsTextInput.value || "";
      const rawLines = rawVal
        .replace(/\r\n/g, "\n")
        .split("\n")
        .map((ln) => ln.replace(LRC_TIME_RE, "").trim())
        .filter(Boolean);
      if (!rawLines.length) {
        showError("Nhập các dòng lời bài hát trước khi chia đều thời gian.");
        return;
      }
      const hasLrcTimestamps = new RegExp(LRC_TIME_RE.source).test(rawVal);
      const hasExistingCues = Array.isArray(state.lyricCues) && state.lyricCues.some(
        (c) => (Array.isArray(c.words) && c.words.length > 0) || Number(c.start) > 0.05
      );
      if (hasLrcTimestamps || hasExistingCues) {
        const confirmed = window.confirm(
          "Danh sách đã có mốc thời gian được đồng bộ từ AI hoặc file .LRC.\n" +
          "Bạn có chắc chắn muốn xóa mốc cũ và chia đều lại thời gian không?"
        );
        if (!confirmed) return;
      }
      showError("");
      const tl = computePreviewTimeline();
      const totalDur = tl.totalDuration || Number(state.totalDuration) || 30;
      const lead = Math.min(0.4, totalDur * 0.05);
      const step = Math.max(0.5, totalDur - lead * 2) / rawLines.length;
      const lrc = rawLines.map((ln, i) => `${formatLrcTs(lead + i * step)} ${ln}`).join("\n");
      state.lyricsText = lrc;
      state.lyricsEnabled = true;
      els.lyricsTextInput.value = lrc;
      els.lyricsEnabledCheck.checked = true;
      syncCuesFromText();
      drawPreviewFrame();
    });

    function stopTapSync() {
      state.tapSync.active = false;
      els.tapSyncBox.classList.add("hidden");
      els.btnToggleTapSync.textContent = "🎙️ Tap Sync";
      stopPreview();
    }

    function updateTapSyncHint() {
      const ts = state.tapSync;
      if (ts.cursor >= ts.lines.length) {
        stopTapSync();
        return;
      }
      const nextLine = ts.lines[ts.cursor];
      els.tapSyncHint.textContent = `Dòng ${ts.cursor + 1}/${ts.lines.length}: "${nextLine}"`;
    }

    function stampNextTapLine() {
      const ts = state.tapSync;
      if (!ts.active || ts.cursor >= ts.lines.length) return;
      const srcTr = getAudioTrackObj(state.lyricSource || "audio1");
      const curTime = (srcTr.data && srcTr.playerEl && !srcTr.playerEl.paused)
        ? Math.max(0, srcTr.playerEl.currentTime - getAudioTrimBounds(srcTr.key).start)
        : state.preview.time;
      ts.stamped.push(`${formatLrcTs(curTime)} ${ts.lines[ts.cursor]}`);
      ts.cursor += 1;
      const merged = [
        ...ts.stamped,
        ...ts.lines.slice(ts.cursor),
      ].join("\n");
      state.lyricsText = merged;
      els.lyricsTextInput.value = merged;
      syncCuesFromText();
      drawPreviewFrame();
      updateTapSyncHint();
    }

    els.btnToggleTapSync.addEventListener("click", () => {
      if (state.tapSync.active) {
        stopTapSync();
        return;
      }
      const lines = els.lyricsTextInput.value
        .replace(/\r\n/g, "\n")
        .split("\n")
        .map((ln) => ln.replace(LRC_TIME_RE, "").trim())
        .filter(Boolean);
      if (!lines.length) {
        showError("Hãy nhập lời bài hát (mỗi câu 1 dòng) trước khi bật Tap Sync.");
        return;
      }
      showError("");
      state.tapSync = { active: true, lines, stamped: [], cursor: 0 };
      state.lyricsEnabled = true;
      els.lyricsEnabledCheck.checked = true;
      els.tapSyncBox.classList.remove("hidden");
      els.btnToggleTapSync.textContent = "⏹ Dừng Tap Sync";
      state.preview.time = 0;
      const tapSrc = getAudioTrackObj(state.lyricSource || "audio1");
      if (tapSrc.data && tapSrc.playerEl) {
        tapSrc.playerEl.currentTime = getAudioTrimBounds(tapSrc.key).start;
        if (!state.slides.length) {
          tapSrc.playerEl.play().catch(() => {});
        }
      }
      if (state.slides.length) startPreview();
      updateTapSyncHint();
    });

    els.btnTapStamp.addEventListener("click", stampNextTapLine);
    document.addEventListener("keydown", (e) => {
      if (!state.tapSync.active) return;
      if (e.target && (e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT")) return;
      if (e.code === "Space" || e.code === "Enter") {
        e.preventDefault();
        stampNextTapLine();
      }
    });

    els.btnRender.addEventListener("click", startRender);
    els.btnCancelRender.addEventListener("click", async () => {
      if (state.activeJobId) {
        await fetch(`/api/jobs/${state.activeJobId}/cancel`, { method: "POST" });
      }
    });

    // ---- Visualizer Controls ----
    function syncVisualizerInputs() {
      const vz = state.visualizer || {};
      if (els.visualizerWaveCheck) els.visualizerWaveCheck.checked = Boolean(vz.waveformEnabled);
      if (els.visualizerVinylCheck) els.visualizerVinylCheck.checked = Boolean(vz.vinylEnabled);
      if (els.vizSongInput) els.vizSongInput.value = vz.songTitle || "";
      if (els.vizArtistInput) els.vizArtistInput.value = vz.artistName || "";
    }
    syncVisualizerInputs();

    if (els.visualizerWaveCheck) {
      els.visualizerWaveCheck.addEventListener("change", () => {
        state.visualizer.waveformEnabled = els.visualizerWaveCheck.checked;
        const primTr = getAudioTrackObj(state.lyricSource || "audio1");
        const activeTr = primTr.data ? primTr : (state.audio ? getAudioTrackObj("audio1") : getAudioTrackObj("audio2"));
        if (state.visualizer.waveformEnabled && activeTr.data && activeTr.playerEl && (state.preview.playing || activeTr.getDemoPlaying()) && typeof window.ensureAudioAnalyser === "function") {
          window.ensureAudioAnalyser(activeTr.playerEl);
        }
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.visualizerVinylCheck) {
      els.visualizerVinylCheck.addEventListener("change", () => {
        state.visualizer.vinylEnabled = els.visualizerVinylCheck.checked;
        syncPresetAfterManualChange();
        drawPreviewFrame();
      });
    }
    if (els.vizSongInput) {
      els.vizSongInput.addEventListener("input", () => {
        state.visualizer.songTitle = els.vizSongInput.value;
        drawPreviewFrame();
      });
    }
    if (els.vizArtistInput) {
      els.vizArtistInput.addEventListener("input", () => {
        state.visualizer.artistName = els.vizArtistInput.value;
        drawPreviewFrame();
      });
    }

    // ---- Interactive 4-Corner Transform Box Controller (Lyric / Visualizer / Vinyl / Song Badge) ----
    const TRANSFORM_LABELS = {
      lyric: "📝 Lyric",
      visualizer: "〰️ Sóng nhạc",
      vinyl: "💿 Đĩa than",
      song_badge: "🏷️ Nhãn bài hát",
    };

    function isTransformObjEnabled(key) {
      if (key === "lyric") return Boolean(state.lyricsEnabled);
      if (key === "visualizer") return Boolean(state.visualizer && state.visualizer.waveformEnabled);
      if (key === "vinyl") return Boolean(state.visualizer && state.visualizer.vinylEnabled);
      if (key === "song_badge") return Boolean(state.songBadge && state.songBadge.enabled);
      return false;
    }

    function pickDefaultTransformTarget() {
      if (state.selectedTransformTarget && isTransformObjEnabled(state.selectedTransformTarget)) {
        return state.selectedTransformTarget;
      }
      if (isTransformObjEnabled("lyric")) return "lyric";
      if (isTransformObjEnabled("song_badge")) return "song_badge";
      if (isTransformObjEnabled("visualizer")) return "visualizer";
      if (isTransformObjEnabled("vinyl")) return "vinyl";
      return "lyric";
    }

    function syncTransformToolbarUI() {
      if (els.btnToggleTransformMode) {
        els.btnToggleTransformMode.classList.toggle("active", Boolean(state.transformMode));
      }
      if (els.transformTargetPills) {
        els.transformTargetPills.classList.toggle("hidden", !state.transformMode);
        els.transformTargetPills.querySelectorAll(".tb-target-chip").forEach((chip) => {
          chip.classList.toggle("active", chip.dataset.box === state.selectedTransformTarget);
        });
      }
    }

    function renderTransformBoxOverlay(snapV = false, snapH = false) {
      const layer = els.previewTransformLayer;
      const boxEl = els.activeTransformBox;
      const canvas = els.previewCanvas;
      if (!layer || !boxEl || !canvas) return;

      const cW = canvas.offsetWidth || canvas.width || 360;
      const cH = canvas.offsetHeight || canvas.height || 640;
      layer.style.left = `${canvas.offsetLeft}px`;
      layer.style.top = `${canvas.offsetTop}px`;
      layer.style.width = `${cW}px`;
      layer.style.height = `${cH}px`;

      if (els.snapGuideV) els.snapGuideV.classList.toggle("hidden", !snapV);
      if (els.snapGuideH) els.snapGuideH.classList.toggle("hidden", !snapH);

      const target = state.selectedTransformTarget;
      const shouldShow = Boolean(target && (state.transformMode || isTransformObjEnabled(target)));
      if (!shouldShow) {
        boxEl.classList.add("hidden");
        boxEl.dataset.target = "";
        syncTransformToolbarUI();
        return;
      }

      const nb = getNormalizedBox(target, canvas.width, canvas.height);
      boxEl.classList.remove("hidden");
      boxEl.dataset.target = target;
      boxEl.style.left = `${(nb.x * 100).toFixed(3)}%`;
      boxEl.style.top = `${(nb.y * 100).toFixed(3)}%`;
      boxEl.style.width = `${(nb.w * 100).toFixed(3)}%`;
      boxEl.style.height = `${(nb.h * 100).toFixed(3)}%`;
      if (els.transformBoxBadge) {
        els.transformBoxBadge.textContent = TRANSFORM_LABELS[target] || target;
      }
      syncTransformToolbarUI();
    }

    function hitTestTransformObject(nx, ny) {
      const canvas = els.previewCanvas;
      const w = (canvas && canvas.width) || 360;
      const h = (canvas && canvas.height) || 640;
      const order = ["song_badge", "vinyl", "visualizer", "lyric"];
      for (const key of order) {
        if (!isTransformObjEnabled(key)) continue;
        const b = getNormalizedBox(key, w, h);
        if (nx >= b.x - 0.01 && nx <= b.x + b.w + 0.01 && ny >= b.y - 0.01 && ny <= b.y + b.h + 0.01) {
          return key;
        }
      }
      return null;
    }

    if (els.btnToggleTransformMode) {
      els.btnToggleTransformMode.addEventListener("click", () => {
        state.transformMode = !state.transformMode;
        if (state.transformMode) {
          state.selectedTransformTarget = pickDefaultTransformTarget();
        } else {
          state.selectedTransformTarget = null;
        }
        syncTransformToolbarUI();
        renderTransformBoxOverlay();
      });
    }

    if (els.transformTargetPills) {
      els.transformTargetPills.querySelectorAll(".tb-target-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
          const key = chip.dataset.box;
          state.selectedTransformTarget = key;
          if (key === "lyric" && !state.lyricsEnabled) {
            state.lyricsEnabled = true;
            if (els.lyricsEnabledCheck) els.lyricsEnabledCheck.checked = true;
          } else if (key === "visualizer" && !state.visualizer.waveformEnabled) {
            state.visualizer.waveformEnabled = true;
            if (els.visualizerWaveCheck) els.visualizerWaveCheck.checked = true;
          } else if (key === "vinyl" && !state.visualizer.vinylEnabled) {
            state.visualizer.vinylEnabled = true;
            if (els.visualizerVinylCheck) els.visualizerVinylCheck.checked = true;
          } else if (key === "song_badge" && !state.songBadge.enabled) {
            state.songBadge.enabled = true;
            if (els.songBadgeEnabledCheck) els.songBadgeEnabledCheck.checked = true;
          }
          drawPreviewFrame();
          renderTransformBoxOverlay();
        });
      });
    }

    if (els.btnResetTransformBoxes) {
      els.btnResetTransformBoxes.addEventListener("click", () => {
        state.transformBoxes = { lyric: null, visualizer: null, vinyl: null, song_badge: null };
        state.boxCustomized = { lyric: false, visualizer: false, vinyl: false, song_badge: false };
        if (state.lyricCustom) state.lyricCustom.yPercent = null;
        syncLyricCustomInputsFromPreset();
        drawPreviewFrame();
        renderTransformBoxOverlay();
      });
    }

    if (els.previewTransformLayer && els.activeTransformBox) {
      let boxDrag = null;

      els.previewTransformLayer.addEventListener("pointerdown", (e) => {
        const layer = els.previewTransformLayer;
        const rect = layer.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const nx = (e.clientX - rect.left) / rect.width;
        const ny = (e.clientY - rect.top) / rect.height;

        const handleEl = e.target.closest(".tb-handle");
        const onActiveBox = e.target === els.activeTransformBox || els.activeTransformBox.contains(e.target);

        if (handleEl && state.selectedTransformTarget) {
          e.stopPropagation();
          const target = state.selectedTransformTarget;
          const orig = getNormalizedBox(target, els.previewCanvas.width, els.previewCanvas.height);
          layer.setPointerCapture(e.pointerId);
          boxDrag = {
            pointerId: e.pointerId,
            mode: "resize",
            handle: handleEl.dataset.handle,
            target,
            startClientX: e.clientX,
            startClientY: e.clientY,
            rectW: rect.width,
            rectH: rect.height,
            orig,
          };
          return;
        }

        if (onActiveBox && state.selectedTransformTarget) {
          e.stopPropagation();
          const target = state.selectedTransformTarget;
          const orig = getNormalizedBox(target, els.previewCanvas.width, els.previewCanvas.height);
          layer.setPointerCapture(e.pointerId);
          boxDrag = {
            pointerId: e.pointerId,
            mode: "move",
            target,
            startClientX: e.clientX,
            startClientY: e.clientY,
            rectW: rect.width,
            rectH: rect.height,
            orig,
          };
          return;
        }

        const hit = hitTestTransformObject(nx, ny);
        if (hit) {
          e.stopPropagation();
          state.selectedTransformTarget = hit;
          const orig = getNormalizedBox(hit, els.previewCanvas.width, els.previewCanvas.height);
          renderTransformBoxOverlay();
          layer.setPointerCapture(e.pointerId);
          boxDrag = {
            pointerId: e.pointerId,
            mode: "move",
            target: hit,
            startClientX: e.clientX,
            startClientY: e.clientY,
            rectW: rect.width,
            rectH: rect.height,
            orig,
          };
        } else if (!state.transformMode) {
          state.selectedTransformTarget = null;
          renderTransformBoxOverlay();
        }
      });

      els.previewTransformLayer.addEventListener("pointermove", (e) => {
        if (!boxDrag || e.pointerId !== boxDrag.pointerId) return;
        const dx = (e.clientX - boxDrag.startClientX) / Math.max(1, boxDrag.rectW);
        const dy = (e.clientY - boxDrag.startClientY) / Math.max(1, boxDrag.rectH);
        const target = boxDrag.target;
        const orig = boxDrag.orig;
        const cw = (els.previewCanvas && els.previewCanvas.width) || 360;
        const ch = (els.previewCanvas && els.previewCanvas.height) || 640;

        let snapV = false;
        let snapH = false;
        let nextBox = { ...orig };

        if (boxDrag.mode === "move") {
          let nx = Math.max(0, Math.min(1 - orig.w, orig.x + dx));
          let ny = Math.max(0, Math.min(1 - orig.h, orig.y + dy));
          const cx = nx + orig.w / 2;
          const cy = ny + orig.h / 2;
          if (Math.abs(cx - 0.5) < 0.015) {
            nx = Math.max(0, Math.min(1 - orig.w, 0.5 - orig.w / 2));
            snapV = true;
          }
          if (Math.abs(cy - 0.5) < 0.015) {
            ny = Math.max(0, Math.min(1 - orig.h, 0.5 - orig.h / 2));
            snapH = true;
          }
          nextBox = { x: nx, y: ny, w: orig.w, h: orig.h };
        } else {
          // 4-corner resize keeping opposite corner anchored inside [0, 1]
          const hnd = boxDrag.handle;
          const leftFixed = hnd === "tr" || hnd === "br";
          const topFixed = hnd === "bl" || hnd === "br";
          const anchorX = leftFixed ? orig.x : orig.x + orig.w;
          const anchorY = topFixed ? orig.y : orig.y + orig.h;

          if (target === "vinyl") {
            const minPx = 32;
            const maxXSpanPx = (leftFixed ? (1 - anchorX) : anchorX) * cw;
            const maxYSpanPx = (topFixed ? (1 - anchorY) : anchorY) * ch;
            const maxPx = Math.max(minPx, Math.min(Math.min(cw, ch) * 0.85, maxXSpanPx, maxYSpanPx));
            const rawPxX = Math.abs((leftFixed ? orig.x + orig.w + dx : orig.x + dx) - anchorX) * cw;
            const rawPxY = Math.abs((topFixed ? orig.y + orig.h + dy : orig.y + dy) - anchorY) * ch;
            const pxSz = Math.max(minPx, Math.min(maxPx, Math.max(rawPxX, rawPxY)));
            const nw = pxSz / cw;
            const nh = pxSz / ch;
            nextBox = {
              x: leftFixed ? anchorX : Math.max(0, anchorX - nw),
              y: topFixed ? anchorY : Math.max(0, anchorY - nh),
              w: nw,
              h: nh,
            };
          } else {
            const minW = target === "visualizer" ? 0.10 : 0.15;
            const minH = target === "visualizer" ? 0.035 : 0.05;
            let rawX2 = leftFixed ? Math.min(1, orig.x + orig.w + dx) : Math.max(0, orig.x + dx);
            let rawY2 = topFixed ? Math.min(1, orig.y + orig.h + dy) : Math.max(0, orig.y + dy);
            if (leftFixed) rawX2 = Math.max(anchorX + minW, rawX2);
            else rawX2 = Math.min(anchorX - minW, rawX2);
            if (topFixed) rawY2 = Math.max(anchorY + minH, rawY2);
            else rawY2 = Math.min(anchorY - minH, rawY2);
            const nx = leftFixed ? anchorX : rawX2;
            const ny = topFixed ? anchorY : rawY2;
            nextBox = {
              x: nx,
              y: ny,
              w: Math.max(minW, Math.min(1 - nx, Math.abs(rawX2 - anchorX))),
              h: Math.max(minH, Math.min(1 - ny, Math.abs(rawY2 - anchorY))),
            };
          }
        }

        const clamped = clampNormalizedBox(nextBox, target, cw, ch);
        state.transformBoxes[target] = clamped;
        state.boxCustomized[target] = true;
        if (target === "lyric") {
          const yCenterPct = Math.max(10, Math.min(90, Math.round((clamped.y + clamped.h / 2) * 100)));
          state.lyricCustom.yPercent = yCenterPct;
          if (els.lyricYPercentRange) els.lyricYPercentRange.value = String(yCenterPct);
          if (els.lyricYPercentVal) els.lyricYPercentVal.textContent = `${yCenterPct}%`;
        }
        drawPreviewFrame();
        renderTransformBoxOverlay(snapV, snapH);
      });

      const endBoxDrag = (e) => {
        if (boxDrag && e.pointerId === boxDrag.pointerId) {
          boxDrag = null;
          renderTransformBoxOverlay(false, false);
        }
      };
      els.previewTransformLayer.addEventListener("pointerup", endBoxDrag);
      els.previewTransformLayer.addEventListener("pointercancel", endBoxDrag);
    }

    // ---- Save & Load Studio Project (.json) ----
    function exportProjectJson() {
      const [vw, vh] = getTargetVideoDims();
      const projectData = {
        app: "VideoMakerStudio",
        version: 3,
        savedAt: new Date().toISOString(),
        slides: (state.slides || []).map((s) => ({
          imageId: s.imageId,
          name: s.name,
          mediaType: s.mediaType || "image",
          width: s.width,
          height: s.height,
          url: s.url,
          thumbUrl: s.thumbUrl,
          duration: Number(s.duration) || 4,
          sourceDuration: s.sourceDuration != null ? Number(s.sourceDuration) : null,
          trimStart: Number(s.trimStart || 0),
          trimEnd: s.trimEnd != null ? Number(s.trimEnd) : null,
          keepAudio: s.keepAudio !== false,
          hasAudio: Boolean(s.hasAudio),
          photoEffect: s.photoEffect || "auto_mix",
          transitionAfter: s.transitionAfter || "default",
        })),
        audio: state.audio ? {
          id: state.audio.id,
          name: state.audio.name,
          url: state.audio.url,
          duration: state.audioDurationSec || state.audio.duration || 0,
          peaks: Array.isArray(state.audioPeaks) ? state.audioPeaks : [],
        } : null,
        audioStartSec: Number(state.audioStartSec) || 0,
        audioEndSec: state.audioEndSec != null ? Number(state.audioEndSec) : null,
        audioVolume: Number(state.audioVolume),
        audio1Muted: Boolean(state.audio1Muted),
        audio2: state.audio2 && state.audio2.data ? {
          id: state.audio2.data.id,
          name: state.audio2.data.name,
          url: state.audio2.data.url,
          duration: state.audio2.durationSec || state.audio2.data.duration || 0,
          peaks: Array.isArray(state.audio2.peaks) ? state.audio2.peaks : [],
        } : null,
        audio2StartSec: Number(state.audio2 && state.audio2.startSec) || 0,
        audio2EndSec: state.audio2 && state.audio2.endSec != null ? Number(state.audio2.endSec) : null,
        audio2Volume: Number(state.audio2 ? state.audio2.volume : 0.5),
        audio2Muted: Boolean(state.audio2 && state.audio2.muted),
        audio2FullTrackCues: (state.audio2 && state.audio2.fullTrackCues) || [],
        lyricSource: state.lyricSource || "audio1",
        autoSyncDuration: Boolean(state.autoSyncDuration),
        videoVolume: Number(state.videoVolume),
        audioFade: Boolean(state.audioFade),
        beatInfo: state.beatInfo || { bpm: 0, beatTimes: [], cutTimes: [] },
        timingMode: state.timingMode,
        totalDuration: Number(state.totalDuration) || 30,
        defaultPhotoEffect: state.defaultPhotoEffect,
        defaultTransition: state.defaultTransition,
        transitionDuration: Number(state.transitionDuration) || 0.6,
        proVfx: (els.proVfxSelect && els.proVfxSelect.value) || state.proVfx || "none",
        proVfxIntensity: state.proVfxIntensity != null ? Number(state.proVfxIntensity) : 80,
        aspectRatio: state.aspectRatio,
        layoutMode: state.layoutMode,
        colorFilter: state.colorFilter,
        filterIntensity: Number(state.filterIntensity),
        particles: state.particles,
        fps: Number(state.fps) || 30,
        introOutro: state.introOutro,
        themedFrame: state.themedFrame || "none",
        blendOverlay: state.blendOverlay || "none",
        blendOverlayOpacity: Number(state.blendOverlayOpacity != null ? state.blendOverlayOpacity : 65),
        activePresetId: state.activePresetId || "custom",
        activePresetName: (() => {
          const ap = (state.meta && state.meta.quickPresets || []).find((p) => p.id === state.activePresetId);
          return ap ? ap.name : "Tùy chỉnh (Custom)";
        })(),
        visualizer: { ...(state.visualizer || {}) },
        songBadge: { ...(state.songBadge || { enabled: false, title: "", artist: "" }) },
        lyric_box: getNormalizedBox("lyric", vw, vh),
        visualizer_box: getNormalizedBox("visualizer", vw, vh),
        vinyl_box: getNormalizedBox("vinyl", vw, vh),
        song_badge_box: getNormalizedBox("song_badge", vw, vh),
        boxCustomized: { ...(state.boxCustomized || { lyric: false, visualizer: false, vinyl: false, song_badge: false }) },
        lyricsEnabled: Boolean(state.lyricsEnabled),
        multiLineLyric: Boolean(state.multiLineLyric),
        textStylePreset: state.textStylePreset || "clean_shadow",
        lyricsText: state.lyricsText || "",
        lyricCues: state.lyricCues || [],
        fullTrackCues: state.fullTrackCues || [],
        lyricsAnimation: state.lyricsAnimation,
        lyricsStyle: state.lyricsStyle,
        lyricsPosition: state.lyricsPosition,
        lyricsSize: state.lyricsSize,
        lyricsOffset: Number(state.lyricsOffset) || 0,
        lyricCustom: { ...(state.lyricCustom || {}) },
        outputName: els.outputNameInput ? els.outputNameInput.value.trim() : "",
      };

      const blob = new Blob([JSON.stringify(projectData, null, 2)], { type: "application/json" });
      const dlUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const now = new Date();
      const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}_${String(now.getHours()).padStart(2, "0")}${String(now.getMinutes()).padStart(2, "0")}`;
      const stem = (projectData.outputName || `studio_project_${stamp}`).replace(/[^a-zA-Z0-9_-]+/g, "_");
      a.href = dlUrl;
      a.download = `${stem}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(dlUrl), 2500);
    }

    async function importProjectJson(file) {
      if (!file) return;
      try {
        const rawText = await file.text();
        const proj = JSON.parse(rawText);
        if (!proj || typeof proj !== "object") throw new Error("File JSON không hợp lệ.");

        stopPreview();
        stopAudioDemo();
        showError("");

        state.timingMode = proj.timingMode === "per_slide" ? "per_slide" : "auto";
        state.totalDuration = Number(proj.totalDuration) || 30;
        state.defaultPhotoEffect = proj.defaultPhotoEffect || "auto_mix";
        state.defaultTransition = proj.defaultTransition || "cross_dissolve";
        state.transitionDuration = Number(proj.transitionDuration) || 0.6;
        state.aspectRatio = proj.aspectRatio || "9:16";
        state.layoutMode = proj.layoutMode || "blur_bg_rounded";
        state.colorFilter = proj.colorFilter || "original";
        state.filterIntensity = proj.filterIntensity != null ? Number(proj.filterIntensity) : 100;
        state.particles = proj.particles || "none";
        state.fps = Number(proj.fps) || 30;
        state.introOutro = proj.introOutro || "fade_black";
        state.themedFrame = proj.themedFrame || "none";
        state.blendOverlay = proj.blendOverlay || "none";
        state.blendOverlayOpacity = proj.blendOverlayOpacity != null ? Number(proj.blendOverlayOpacity) : 65;
        state.activePresetId = proj.activePresetId || "custom";
        state.proVfx = proj.proVfx || "none";
        state.proVfxIntensity = proj.proVfxIntensity != null ? Number(proj.proVfxIntensity) : 80;
        state.visualizer = {
          waveformEnabled: Boolean(proj.visualizer && proj.visualizer.waveformEnabled),
          vinylEnabled: Boolean(proj.visualizer && proj.visualizer.vinylEnabled),
          songTitle: (proj.visualizer && proj.visualizer.songTitle) || "",
          artistName: (proj.visualizer && proj.visualizer.artistName) || "",
        };
        state.songBadge = {
          enabled: Boolean(proj.songBadge && proj.songBadge.enabled),
          title: (proj.songBadge && proj.songBadge.title) || "",
          artist: (proj.songBadge && proj.songBadge.artist) || "",
        };
        state.beatInfo = proj.beatInfo || { bpm: 0, beatTimes: [], cutTimes: [] };

        state.lyricsEnabled = Boolean(proj.lyricsEnabled);
        state.multiLineLyric = Boolean(proj.multiLineLyric);
        state.textStylePreset = proj.textStylePreset || "clean_shadow";
        state.lyricsText = proj.lyricsText || "";
        state.lyricCues = Array.isArray(proj.lyricCues) ? proj.lyricCues : [];
        state.fullTrackCues = Array.isArray(proj.fullTrackCues) ? proj.fullTrackCues : [];
        state.lyricsAnimation = proj.lyricsAnimation || "karaoke_word_highlight";
        state.lyricsStyle = proj.lyricsStyle || "modern_clean";
        state.lyricsPosition = proj.lyricsPosition || "bottom_safe";
        state.lyricsSize = proj.lyricsSize || "medium";
        state.lyricsOffset = Number(proj.lyricsOffset) || 0;
        state.lyricCustom = {
          fontFamily: (proj.lyricCustom && proj.lyricCustom.fontFamily) || "",
          fontItalic: Boolean(proj.lyricCustom && proj.lyricCustom.fontItalic),
          fontScalePercent: (proj.lyricCustom && proj.lyricCustom.fontScalePercent) || 100,
          textColor: (proj.lyricCustom && proj.lyricCustom.textColor) || "",
          strokeColor: (proj.lyricCustom && proj.lyricCustom.strokeColor) || "#000000",
          strokeEnabled: proj.lyricCustom ? proj.lyricCustom.strokeEnabled : null,
          yPercent: proj.lyricCustom && proj.lyricCustom.yPercent != null ? proj.lyricCustom.yPercent : null,
        };

        // Restore UI controls
        setTimingMode(state.timingMode);
        els.totalDurationInput.value = String(state.totalDuration);
        els.defaultPhotoEffect.value = state.defaultPhotoEffect;
        els.defaultTransition.value = state.defaultTransition;
        els.transitionDurationInput.value = String(state.transitionDuration);
        els.transitionDurationValue.textContent = `${state.transitionDuration.toFixed(2)}s`;
        els.aspectRatioSelect.value = state.aspectRatio;
        els.fpsSelect.value = String(state.fps);
        if (els.proVfxSelect) {
          els.proVfxSelect.value = state.proVfx;
          if (els.proVfxBadge) {
            const opt = els.proVfxSelect.options[els.proVfxSelect.selectedIndex];
            els.proVfxBadge.textContent = state.proVfx === "none" ? "Tắt" : (opt ? opt.text.split(" (")[0] : state.proVfx);
          }
          syncProVfxControlsUI();
        }
        if (els.outputNameInput && proj.outputName != null) els.outputNameInput.value = proj.outputName;

        state.lyricSource = proj.lyricSource === "audio2" ? "audio2" : "audio1";
        state.autoSyncDuration = proj.autoSyncDuration !== false;
        if (els.autoSyncDurationCheck) els.autoSyncDurationCheck.checked = state.autoSyncDuration;
        state.audioVolume = proj.audioVolume != null ? Number(proj.audioVolume) : 1.0;
        state.audio1Muted = Boolean(proj.audio1Muted);
        state.audioFade = proj.audioFade !== false;
        state.audioStartSec = Number(proj.audioStartSec) || 0;
        state.audioEndSec = proj.audioEndSec != null ? Number(proj.audioEndSec) : null;

        state.audio2.volume = proj.audio2Volume != null ? Number(proj.audio2Volume) : 0.5;
        state.audio2.muted = Boolean(proj.audio2Muted);
        state.audio2.startSec = Number(proj.audio2StartSec) || 0;
        state.audio2.endSec = proj.audio2EndSec != null ? Number(proj.audio2EndSec) : null;
        state.audio2.fullTrackCues = Array.isArray(proj.audio2FullTrackCues) ? proj.audio2FullTrackCues : [];

        state.videoVolume = proj.videoVolume != null ? Number(proj.videoVolume) : 1.0;

        const impLb = proj.lyric_box || proj.lyricBox || null;
        const impVb = proj.visualizer_box || proj.visualizerBox || null;
        const impNb = proj.vinyl_box || proj.vinylBox || null;
        const impSb = proj.song_badge_box || proj.songBadgeBox || null;
        const impCust = proj.boxCustomized || {};
        state.transformBoxes = {
          lyric: impLb ? { ...impLb } : null,
          visualizer: impVb ? { ...impVb } : null,
          vinyl: impNb ? { ...impNb } : null,
          song_badge: impSb ? { ...impSb } : null,
        };
        state.boxCustomized = {
          lyric: Boolean(impCust.lyric != null ? impCust.lyric : impLb),
          visualizer: Boolean(impCust.visualizer != null ? impCust.visualizer : impVb),
          vinyl: Boolean(impCust.vinyl != null ? impCust.vinyl : impNb),
          song_badge: Boolean(impCust.song_badge != null ? impCust.song_badge : impSb),
        };

        if (els.audioVolumeRange) {
          els.audioVolumeRange.value = String(Math.round(state.audioVolume * 100));
          els.audioVolumeValue.textContent = `${Math.round(state.audioVolume * 100)}%`;
        }
        if (els.audio2VolumeRange) {
          els.audio2VolumeRange.value = String(Math.round(state.audio2.volume * 100));
          els.audio2VolumeValue.textContent = `${Math.round(state.audio2.volume * 100)}%`;
        }
        if (els.videoVolumeRange) {
          els.videoVolumeRange.value = String(Math.round(state.videoVolume * 100));
          els.videoVolumeValue.textContent = `${Math.round(state.videoVolume * 100)}%`;
        }
        if (els.audioFadeCheck) els.audioFadeCheck.checked = state.audioFade;
        updateMuteBtnUI("audio1");
        updateMuteBtnUI("audio2");
        updateLyricSourceUI();

        els.lyricsEnabledCheck.checked = state.lyricsEnabled;
        els.lyricsTextInput.value = state.lyricsText;
        els.lyricOffsetInput.value = String(state.lyricsOffset);
        els.lyricSizeSelect.value = state.lyricsSize;

        syncVisualizerInputs();
        renderQuickPresetsUI();
        renderLayoutUI();
        renderColorFilterUI();
        renderParticleUI();
        renderIntroOutroUI();
        renderThemedAndBlendUI();
        renderLyricControlsUI();
        els.lyricStyleSelect.value = state.lyricsStyle;
        els.lyricPositionSelect.value = state.lyricsPosition;
        syncLyricCustomInputsFromPreset();
        renderQuickLyricEditor();

        if (state.beatInfo && state.beatInfo.bpm) {
          els.beatBpmBadge.textContent = `${Math.round(state.beatInfo.bpm)} BPM`;
          els.beatBpmBadge.classList.remove("hidden");
        } else {
          els.beatBpmBadge.classList.add("hidden");
        }

        // Restore Audio 1 & Audio 2 if present on server
        const missingAssets = [];
        const restoreAudioList = [
          { key: "audio1", obj: proj.audio },
          { key: "audio2", obj: proj.audio2 },
        ];
        for (const itemA of restoreAudioList) {
          const aObj = itemA.obj;
          const tr = getAudioTrackObj(itemA.key);
          if (!aObj || !aObj.url) {
            clearAudioTrack(itemA.key);
            continue;
          }
          try {
            const headRes = await fetch(aObj.url, { headers: { Range: "bytes=0-0" } });
            if (headRes.ok) {
              tr.setData(aObj);
              tr.setDuration(Number(aObj.duration) || 0);
              let peaksArr = Array.isArray(aObj.peaks) ? aObj.peaks : [];
              if (!peaksArr.length) {
                try {
                  const wfRes = await fetch(`/api/audio-waveform/${encodeURIComponent(aObj.id)}`);
                  if (wfRes.ok) {
                    const wfData = await wfRes.json();
                    peaksArr = Array.isArray(wfData.peaks) ? wfData.peaks : [];
                  }
                } catch (_) {}
              }
              tr.setPeaks(peaksArr);
              if (tr.nameEl) tr.nameEl.textContent = `${aObj.name} (Đã khôi phục)`;
              if (tr.clearBtn) tr.clearBtn.classList.remove("hidden");
              if (tr.playerEl) {
                tr.playerEl.src = aObj.url;
                tr.playerEl.classList.remove("hidden");
              }
              renderAudioTrimmerUI(itemA.key);
            } else {
              missingAssets.push(`${tr.label}: ${aObj.name}`);
            }
          } catch (_) {
            missingAssets.push(`${tr.label}: ${aObj.name}`);
          }
        }

        // Restore slides if present on server
        state.slides = [];
        if (Array.isArray(proj.slides)) {
          for (const item of proj.slides) {
            if (!item || !item.url) continue;
            try {
              const chk = await fetch(item.url, { headers: { Range: "bytes=0-0" } });
              if (!chk.ok) {
                missingAssets.push(item.name || item.imageId);
                continue;
              }
              const slObj = {
                uid: `${item.imageId}_${Math.random().toString(36).slice(2, 7)}`,
                imageId: item.imageId,
                name: item.name || item.imageId,
                mediaType: item.mediaType || "image",
                width: item.width || 720,
                height: item.height || 1280,
                url: item.url,
                thumbUrl: item.thumbUrl || item.url,
                duration: Number(item.duration) || 4,
                sourceDuration: item.sourceDuration,
                trimStart: Number(item.trimStart || 0),
                trimEnd: item.trimEnd,
                keepAudio: item.keepAudio !== false,
                hasAudio: Boolean(item.hasAudio),
                photoEffect: item.photoEffect || state.defaultPhotoEffect,
                transitionAfter: item.transitionAfter || "default",
                imgEl: null,
                videoEl: null,
              };
              if (slObj.mediaType === "video") {
                const vEl = document.createElement("video");
                vEl.src = slObj.url;
                vEl.preload = "auto";
                vEl.playsInline = true;
                vEl.muted = false;
                vEl.addEventListener("loadeddata", () => drawPreviewFrame());
                slObj.videoEl = vEl;
                const th = new Image();
                th.src = slObj.thumbUrl;
                th.onload = () => drawPreviewFrame();
                slObj.imgEl = th;
              } else {
                const im = new Image();
                im.src = slObj.url;
                im.onload = () => drawPreviewFrame();
                slObj.imgEl = im;
              }
              state.slides.push(slObj);
            } catch (_) {
              missingAssets.push(item.name || item.imageId);
            }
          }
        }

        renderSlideList();
        renderMultiTrackTimeline();
        updateSummary();
        drawPreviewFrame();

        if (missingAssets.length) {
          showError(`Đã khôi phục cấu hình Project, nhưng ${missingAssets.length} file media cũ không còn trên server: ${missingAssets.slice(0, 3).join(", ")}`);
        }
      } catch (err) {
        showError(`Không mở được file Project: ${err.message}`);
      }
    }

    if (els.btnSaveProject) {
      els.btnSaveProject.addEventListener("click", exportProjectJson);
    }
    if (els.btnLoadProject && els.fileInputProject) {
      els.btnLoadProject.addEventListener("click", () => els.fileInputProject.click());
      els.fileInputProject.addEventListener("change", () => {
        const f = els.fileInputProject.files && els.fileInputProject.files[0];
        if (f) importProjectJson(f);
        els.fileInputProject.value = "";
      });
    }

    function pickRandomNonRepeat(pool, currentVal) {
      const opts = pool.filter((x) => x !== currentVal);
      const src = opts.length ? opts : pool;
      return src[Math.floor(Math.random() * src.length)];
    }

    function arrangeAutoTransformBoxes(layoutId, themedFrame, waveEnabled, vinylEnabled, badgeEnabled, isFast) {
      const boxes = { lyric: null, visualizer: null, vinyl: null, song_badge: null };
      const cust = { lyric: false, visualizer: false, vinyl: false, song_badge: false };

      if (themedFrame === "spotify") {
        boxes.lyric = { x: 0.07, y: 0.57, w: 0.86, h: 0.14 };
        cust.lyric = true;
        if (waveEnabled) {
          boxes.visualizer = { x: 0.06, y: 0.74, w: 0.88, h: 0.055 };
          cust.visualizer = true;
        }
        if (vinylEnabled) {
          boxes.vinyl = { x: 0.81, y: 0.045, w: 0.13, h: 0.075 };
          cust.vinyl = true;
        }
        if (badgeEnabled) {
          boxes.song_badge = { x: 0.045, y: 0.045, w: 0.56, h: 0.095 };
          cust.song_badge = true;
        }
      } else {
        if (layoutId === "cover_art_mode") {
          boxes.lyric = { x: 0.07, y: 0.73, w: 0.86, h: 0.15 };
          cust.lyric = true;
          if (vinylEnabled) {
            boxes.vinyl = { x: 0.80, y: 0.045, w: 0.13, h: 0.075 };
            cust.vinyl = true;
          }
        }
        if (waveEnabled) {
          boxes.visualizer = isFast
            ? { x: 0.03, y: 0.87, w: 0.94, h: 0.10 }
            : { x: 0.12, y: 0.90, w: 0.76, h: 0.055 };
          cust.visualizer = true;
        }
        if (badgeEnabled) {
          boxes.song_badge = themedFrame === "retro_win"
            ? { x: 0.055, y: 0.095, w: 0.56, h: 0.095 }
            : { x: 0.045, y: 0.045, w: 0.56, h: 0.095 };
          cust.song_badge = true;
        }
      }

      state.transformBoxes = boxes;
      state.boxCustomized = cust;
    }

    async function autoComposeVideo() {
      const btn = els.btnAutoStyleCombo;
      const statusBox = els.autoComboStatus;
      const moodSel = els.smartAutoMoodSelect ? els.smartAutoMoodSelect.value : "auto";
      if (btn) {
        btn.disabled = true;
        btn.textContent = "⏳ Đang phân tích & phối...";
      }
      try {
        let bpm = state.beatInfo && state.beatInfo.bpm ? Number(state.beatInfo.bpm) : 0;
        let bassEnergy = state.beatInfo && state.beatInfo.bassEnergy != null ? Number(state.beatInfo.bassEnergy) : 0;
        let analyzedNow = false;
        let lastBeatData = null;

        const beatTrackKey = getAudioTrackObj(state.lyricSource).data
          ? state.lyricSource
          : (state.audio ? "audio1" : (state.audio2.data ? "audio2" : null));
        const beatTrack = beatTrackKey ? getAudioTrackObj(beatTrackKey) : null;

        if (beatTrack && beatTrack.data) {
          try {
            const b = getAudioTrimBounds(beatTrackKey);
            const res = await fetch("/api/analyze-beats", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                audioId: beatTrack.data.id,
                startSec: b.start,
                endSec: b.end,
                numSlides: Math.max(1, state.slides.length),
                transitionDuration: Number(state.transitionDuration) || 0.6,
                density: moodSel === "remix_energetic" ? "energetic" : (moodSel === "ballad_lofi" ? "chill" : "normal"),
              }),
            });
            const data = await res.json();
            if (res.ok && data.bpm) {
              lastBeatData = data;
              state.beatInfo = {
                bpm: data.bpm,
                bassEnergy: data.bassEnergy != null ? Number(data.bassEnergy) : bassEnergy,
                beatTimes: data.beatTimes || [],
                cutTimes: data.cutTimes || [],
              };
              bpm = Number(data.bpm);
              bassEnergy = state.beatInfo.bassEnergy;
              analyzedNow = true;
              if (els.beatBpmBadge) {
                els.beatBpmBadge.textContent = `${Math.round(bpm)} BPM`;
                els.beatBpmBadge.classList.remove("hidden");
              }
            }
          } catch (_) {}
        }

        // Also check live WebAudio bass bins if currently playing
        if (!bassEnergy && window.__vfxAnalyser && window.__vfxFreqData) {
          try {
            window.__vfxAnalyser.getByteFrequencyData(window.__vfxFreqData);
            let s = 0;
            const bins = Math.min(10, window.__vfxFreqData.length);
            for (let i = 0; i < bins; i++) s += window.__vfxFreqData[i];
            bassEnergy = Math.min(1, s / Math.max(1, bins * 255));
          } catch (_) {}
        }

        // Determine musical style tier
        let tier = "medium";
        if (moodSel === "ballad_lofi") tier = "slow";
        else if (moodSel === "remix_energetic") tier = "fast";
        else if (moodSel === "cinematic_mood") tier = "cinematic";
        else {
          if (bpm > 120 || (bpm >= 108 && bassEnergy >= 0.60)) tier = "fast";
          else if (bpm > 0 && bpm < 95) tier = "slow";
          else tier = "medium";
        }

        const nMedia = state.slides.length;
        const hasAudio = Boolean(beatTrack && beatTrack.data);

        // 1. Choose Layout based on media count & tier
        let chosenLayout = "blur_bg_rounded";
        if (nMedia <= 1) {
          chosenLayout = "cover_art_mode";
        } else if (nMedia <= 4) {
          if (tier === "slow") chosenLayout = pickRandomNonRepeat(["polaroid_classic", "magazine_card"], state.layoutMode);
          else if (tier === "fast") chosenLayout = pickRandomNonRepeat(["grid_3_moments", "split_2_horizontal"], state.layoutMode);
          else if (tier === "cinematic") chosenLayout = pickRandomNonRepeat(["cinema_letterbox", "magazine_card"], state.layoutMode);
          else chosenLayout = pickRandomNonRepeat(["grid_3_moments", "polaroid_classic", "magazine_card"], state.layoutMode);
        } else {
          if (tier === "slow") chosenLayout = pickRandomNonRepeat(["blur_bg_rounded", "magazine_card", "polaroid_classic"], state.layoutMode);
          else if (tier === "fast") chosenLayout = pickRandomNonRepeat(["full_fill_crop", "split_2_vertical", "grid_3_moments"], state.layoutMode);
          else if (tier === "cinematic") chosenLayout = pickRandomNonRepeat(["cinema_letterbox", "film_strip_35mm"], state.layoutMode);
          else chosenLayout = pickRandomNonRepeat(["blur_bg_rounded", "full_fill_crop", "film_strip_35mm"], state.layoutMode);
        }

        // 2. Choose coordinated visual, motion, transition, font, lyric, and audio-visual layers
        let chosenFilter, filterInt, chosenMotionPool, chosenTrans, transDur, chosenVfx, chosenFont, fontItalic, chosenLyricAnim, chosenLyricStyle, chosenTextPreset, chosenParticles, chosenBlend, blendOp, chosenFrame, chosenIntro, chosenFps, waveOn, vinylOn, multiLineOn, badgeOn, styleTitle;

        if (tier === "slow") {
          styleTitle = "Lofi Chill / Ballad";
          chosenFilter = pickRandomNonRepeat(["golden_hour", "film_90s", "peach_glow", "polaroid_retro"], state.colorFilter);
          filterInt = 85;
          chosenMotionPool = ["zoom_in_slow", "pan_left_to_right", "pan_right_to_left"];
          chosenTrans = pickRandomNonRepeat(["cross_dissolve", "blur_dissolve"], state.defaultTransition);
          transDur = 0.85;
          chosenVfx = "none";
          chosenFont = pickRandomNonRepeat(["'Dancing Script', cursive", "'Caveat', cursive"], state.lyricCustom && state.lyricCustom.fontFamily);
          fontItalic = false;
          chosenLyricAnim = pickRandomNonRepeat(["karaoke_sweep", "cinematic_expand"], state.lyricsAnimation);
          chosenLyricStyle = "aesthetic_handwriting";
          chosenTextPreset = "clean_shadow";
          chosenParticles = pickRandomNonRepeat(["warm_light_leaks", "bokeh_dream"], state.particles);
          chosenBlend = "light_leak";
          blendOp = 48;
          chosenFrame = "none";
          chosenIntro = "fade_black";
          chosenFps = 24;
          waveOn = nMedia === 1 && hasAudio;
          vinylOn = nMedia === 1;
          multiLineOn = nMedia === 1;
          badgeOn = false;
        } else if (tier === "fast") {
          styleTitle = "Remix / Sôi động";
          chosenFilter = pickRandomNonRepeat(["vibrant_night", "cyberpunk_neon", "candy_pop"], state.colorFilter);
          filterInt = 95;
          chosenMotionPool = ["beat_bounce", "tilt_3d"];
          chosenTrans = pickRandomNonRepeat(["zoom_through_in", "flash_white", "zoom_through_out", "xfade_radial"], state.defaultTransition);
          transDur = 0.4;
          chosenVfx = pickRandomNonRepeat(["rgb_glitch", "flash_strobe", "bass_combo"], state.proVfx);
          chosenFont = pickRandomNonRepeat(["'Anton', sans-serif", "'Montserrat', sans-serif", "'Chakra Petch', sans-serif"], state.lyricCustom && state.lyricCustom.fontFamily);
          fontItalic = false;
          chosenLyricAnim = pickRandomNonRepeat(["cyber_glitch", "wave_stagger"], state.lyricsAnimation);
          chosenLyricStyle = "neon_night_glow";
          chosenTextPreset = "neon_glow";
          chosenParticles = "sparkle_rise";
          chosenBlend = "none";
          blendOp = 0;
          chosenFrame = "none";
          chosenIntro = "none";
          chosenFps = 60;
          waveOn = hasAudio || nMedia === 1;
          vinylOn = nMedia === 1;
          multiLineOn = nMedia === 1;
          badgeOn = false;
        } else if (tier === "cinematic") {
          styleTitle = "Điện ảnh / Tâm trạng";
          chosenFilter = pickRandomNonRepeat(["teal_orange", "kodak_vision", "blockbuster"], state.colorFilter);
          filterInt = 90;
          chosenMotionPool = ["zoom_in_slow", "pan_bottom_to_top"];
          chosenTrans = pickRandomNonRepeat(["dip_to_black", "blur_dissolve", "cross_dissolve"], state.defaultTransition);
          transDur = 0.85;
          chosenVfx = "none";
          chosenFont = pickRandomNonRepeat(["'Cormorant Garamond', serif", "'Playfair Display', serif"], state.lyricCustom && state.lyricCustom.fontFamily);
          fontItalic = chosenFont.includes("Cormorant");
          chosenLyricAnim = "cinematic_expand";
          chosenLyricStyle = "cinema_yellow_sub";
          chosenTextPreset = "cinema_pill";
          chosenParticles = "warm_light_leaks";
          chosenBlend = "film_grain";
          blendOp = 45;
          chosenFrame = "none";
          chosenIntro = "cinema_bars_open";
          chosenFps = 24;
          waveOn = false;
          vinylOn = nMedia === 1;
          multiLineOn = nMedia === 1;
          badgeOn = false;
        } else {
          styleTitle = "Hiện đại / Cân bằng";
          chosenFilter = pickRandomNonRepeat(["k_clean", "kodak_vision", "teal_orange"], state.colorFilter);
          filterInt = 85;
          chosenMotionPool = ["auto_mix"];
          chosenTrans = pickRandomNonRepeat(["xfade_smooth_left", "slide_left", "cross_dissolve"], state.defaultTransition);
          transDur = 0.6;
          chosenVfx = "none";
          chosenFont = pickRandomNonRepeat(["'Be Vietnam Pro', sans-serif", "'Playfair Display', serif"], state.lyricCustom && state.lyricCustom.fontFamily);
          fontItalic = false;
          chosenLyricAnim = pickRandomNonRepeat(["karaoke_sweep", "wave_stagger"], state.lyricsAnimation);
          chosenLyricStyle = "modern_clean";
          chosenTextPreset = "clean_shadow";
          chosenParticles = nMedia === 1 ? "bokeh_dream" : "none";
          chosenBlend = "none";
          blendOp = 0;
          chosenFrame = nMedia === 1 ? "spotify" : "none";
          chosenIntro = "fade_black";
          chosenFps = 30;
          waveOn = hasAudio || nMedia === 1;
          vinylOn = nMedia === 1;
          multiLineOn = nMedia === 1;
          badgeOn = chosenFrame === "spotify";
        }

        // Apply state
        state.layoutMode = chosenLayout;
        state.colorFilter = chosenFilter;
        state.filterIntensity = filterInt;
        state.defaultPhotoEffect = chosenMotionPool[0];
        state.defaultTransition = chosenTrans;
        state.transitionDuration = transDur;
        state.proVfx = chosenVfx;
        state.particles = chosenParticles;
        state.blendOverlay = chosenBlend;
        state.blendOverlayOpacity = blendOp;
        state.themedFrame = chosenFrame;
        state.introOutro = chosenIntro;
        state.fps = chosenFps;
        state.lyricsAnimation = chosenLyricAnim;
        state.lyricsStyle = chosenLyricStyle;
        state.multiLineLyric = multiLineOn;
        state.textStylePreset = chosenTextPreset;
        state.lyricCustom = {
          fontFamily: chosenFont,
          fontItalic: Boolean(fontItalic),
          fontScalePercent: 100,
          textColor: "",
          strokeEnabled: null,
          strokeColor: "",
          yPercent: null,
        };
        if (state.lyricCues.length || state.lyricsText.trim()) {
          state.lyricsEnabled = true;
          if (els.lyricsEnabledCheck) els.lyricsEnabledCheck.checked = true;
        }

        state.visualizer.waveformEnabled = waveOn;
        state.visualizer.vinylEnabled = vinylOn;
        state.songBadge.enabled = badgeOn;
        if ((vinylOn || badgeOn || chosenFrame === "spotify") && beatTrack && beatTrack.data) {
          const cleanName = beatTrack.data.name.replace(/\.[^.]+$/, "").slice(0, 48);
          if (!state.visualizer.songTitle.trim()) state.visualizer.songTitle = cleanName;
          if (badgeOn && !state.songBadge.title.trim()) state.songBadge.title = cleanName;
          if (badgeOn && !state.songBadge.artist.trim()) state.songBadge.artist = "Video Maker Studio";
        }

        // Apply per-slide motion variety cleanly
        state.slides.forEach((sl, idx) => {
          sl.photoEffect = chosenMotionPool[idx % chosenMotionPool.length];
          sl.transitionAfter = "default";
        });

        // 3. Auto-sync duration to audio selection + snap cuts if fast BPM with multiple media
        if (hasAudio) {
          state.autoSyncDuration = true;
          if (els.autoSyncDurationCheck) els.autoSyncDurationCheck.checked = true;
          if (tier === "fast" && nMedia >= 2 && lastBeatData && Array.isArray(lastBeatData.slideDurations) && lastBeatData.slideDurations.length === nMedia) {
            state.slides.forEach((sl, idx) => {
              sl.duration = Math.max(0.5, Number(lastBeatData.slideDurations[idx]) || 2.0);
            });
            state.timingMode = "per_slide";
          } else {
            state.timingMode = "auto";
          }
          setTimingMode(state.timingMode);
          applyAutoSyncVideoDuration();
          syncLyricsToAudioTrim();
        }

        // 4. Arrange Transform Boxes cleanly so nothing collides with main subject
        arrangeAutoTransformBoxes(chosenLayout, chosenFrame, waveOn, vinylOn, badgeOn, tier === "fast");

        state.activeLayoutCategory = "Tất cả";
        state.activeFilterCategory = "Tất cả";
        state.activeParticleCategory = "Tất cả";
        state.activePresetId = "custom";

        syncAllControlsAfterBatchApply();
        preloadFontAndRefresh(chosenFont);

        if (statusBox) {
          const tl = computePreviewTimeline();
          const finalDur = tl.totalDuration || Number(state.totalDuration) || 30;
          const bpmText = bpm > 0 ? `${Math.round(bpm)} BPM` : "Tự do";
          const mediaText = `${Math.max(0, nMedia)} media`;
          statusBox.textContent = `✨ Đã tự động phối phong cách ${styleTitle} (${bpmText}) cho ${mediaText} & đoạn nhạc ${finalDur.toFixed(1)}s`;
          statusBox.classList.remove("hidden");
        }
      } finally {
        if (btn) {
          btn.disabled = false;
          btn.textContent = "✨ Auto Phối Toàn Diện";
        }
      }
    }

    const applyAutoStyleCombo = autoComposeVideo;

    if (els.btnAutoStyleCombo) {
      els.btnAutoStyleCombo.addEventListener("click", autoComposeVideo);
    }

    await loadOutputs();
    updateSummary();
    drawPreviewFrame();
  }

  init().catch((err) => showError(err.message));
})();
