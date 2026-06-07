/* ============================================================
   今日宜练 - 前端应用逻辑
   ============================================================ */

const API = '/api/v1';
const DEFAULT_USER_ID = '11111111-1111-4111-8111-111111111111';
const VENUE_FENGSHUI_KEY = 'gymai-venue-fengshui';
const LAST_PLAN_TITLE_KEY = 'gymai-last-plan-title';
const THEME_KEY = 'gymai-theme';

const TARGET_LABELS = {
  chest: '胸部',
  back: '背部',
  legs: '腿部',
  shoulders: '肩部',
  arms: '手臂',
  core: '核心',
};

function $(id) { return document.getElementById(id); }
function show(id) { const el = $(id); if (el) el.style.display = ''; }
function hide(id) { const el = $(id); if (el) el.style.display = 'none'; }
function setText(id, text) { const el = $(id); if (el) el.textContent = text; }
function val(id) { const el = $(id); return el ? el.value : ''; }

function showLoading(text) {
  const loadingText = $('loading-text');
  const overlay = $('loading-overlay');
  if (loadingText) loadingText.textContent = text || '加载中...';
  if (overlay) overlay.style.display = 'flex';
}

function hideLoading() {
  const overlay = $('loading-overlay');
  if (overlay) overlay.style.display = 'none';
}

function toast(message, type = 'info') {
  const container = $('toast-container');
  if (!container) return;
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.classList.add('fade-out');
    setTimeout(() => el.remove(), 280);
  }, 2800);
}

async function api(method, path, body) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(`${API}${path}`, opts);
  const data = await res.json();
  if (!res.ok) {
    const msg = data?.error?.message || `请求失败 (${res.status})`;
    throw new Error(msg);
  }
  return data;
}

function getStoredVenueFengshui() {
  try {
    const raw = localStorage.getItem(VENUE_FENGSHUI_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function setStoredVenueFengshui(result) {
  if (!result) {
    localStorage.removeItem(VENUE_FENGSHUI_KEY);
    return;
  }
  localStorage.setItem(VENUE_FENGSHUI_KEY, JSON.stringify(result));
}

function formatPills(items, emptyLabel = '暂无') {
  return items?.length
    ? items.map((item) => `<span class="equip-tag">${item}</span>`).join('')
    : `<span style="color:var(--text-muted)">${emptyLabel}</span>`;
}

function syncDefaultUserId() {
  localStorage.setItem('gymai-user-id', DEFAULT_USER_ID);
}

function switchView(name) {
  document.querySelectorAll('.view').forEach((v) => v.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach((n) => n.classList.remove('active'));

  const view = $(`view-${name}`);
  if (view) view.classList.add('active');
  const navItem = document.querySelector(`.nav-item[data-view="${name}"]`);
  if (navItem) navItem.classList.add('active');

  if (name === 'plan') {
    loadTodayPlan().catch(() => {});
  } else if (name === 'stats') {
    loadStats().catch(() => {});
  } else if (name === 'venue') {
    renderStoredVenueFengshui();
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

document.querySelectorAll('.nav-item').forEach((item) => {
  item.addEventListener('click', (e) => {
    e.preventDefault();
    switchView(item.dataset.view);
    document.querySelector('.sidebar')?.classList.remove('open');
  });
});

const savedTheme = localStorage.getItem(THEME_KEY) || 'dark';
document.documentElement.setAttribute('data-theme', savedTheme);
if ($('theme-select')) $('theme-select').value = savedTheme;

$('theme-select')?.addEventListener('change', (e) => {
  document.documentElement.setAttribute('data-theme', e.target.value);
  localStorage.setItem(THEME_KEY, e.target.value);
});

async function loadDashboard() {
  const lastPlanTitle = localStorage.getItem(LAST_PLAN_TITLE_KEY);
  setText('dash-plan-state', lastPlanTitle || '待翻牌');
  setText(
    'dash-plan-copy',
    lastPlanTitle
      ? `上一张翻到的是《${lastPlanTitle}》，今天可以顺着这股气继续走。`
      : '根据恢复、历史、天气和场馆风水，自动生成今日训练方案。',
  );

  try {
    const stats = await api('GET', `/stats/${DEFAULT_USER_ID}`);
    const weekly = stats.weekly || {};
    setText('dash-stats-active-days', weekly.active_days || 0);
    setText('dash-stats-total', stats.total_records_all_time || 0);
  } catch {
    setText('dash-stats-active-days', 0);
    setText('dash-stats-total', 0);
  }
}

function buildPlanRequest() {
  return {
    user_id: DEFAULT_USER_ID,
    manual_state: {
      sleep_quality: 'normal',
      soreness_level: 2,
      available_minutes: 45,
    },
    rhythm_mode: true,
  };
}

async function loadTodayPlan() {
  try {
    showLoading('今日宜练正在翻牌...');
    hide('plan-result');
    const data = await api('POST', '/plans/today', buildPlanRequest());
    renderPlan(data);
    show('plan-result');
    localStorage.setItem(LAST_PLAN_TITLE_KEY, data.title || '今日计划');
    setText('dash-plan-state', data.title || '今日计划');
    setText(
      'dash-plan-copy',
      data.decision?.reason || '今日宜练已经生成，去看看这一卦怎么走。',
    );
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

function renderPlan(data) {
  const targetGroup = data.workout?.target_group || '';
  const targetLabel = TARGET_LABELS[targetGroup] || targetGroup || '综合';

  setText('plan-title', data.title || '今日计划');
  setText('plan-main-copy', data.main_copy || '');
  setText('plan-main-tone', data.main_copy_tone || '气象');
  if (data.main_copy) {
    show('plan-main-copy-card');
  } else {
    hide('plan-main-copy-card');
  }

  setText('plan-reason', data.decision?.reason || '');
  setText('plan-target', targetLabel);
  setText('plan-target-zh', targetLabel);
  setText('plan-id', data.plan_id || '暂无');

  const intensity = data.workout?.intensity || 'medium';
  const badge = $('plan-intensity-badge');
  if (badge) {
    badge.textContent = { low: '低强度', medium: '中强度', high: '高强度' }[intensity] || intensity;
    badge.style.background = intensity === 'high'
      ? 'rgba(255,122,122,0.16)'
      : intensity === 'low'
        ? 'rgba(241,199,79,0.16)'
        : 'rgba(115,216,197,0.16)';
    badge.style.color = intensity === 'high'
      ? 'var(--danger)'
      : intensity === 'low'
        ? 'var(--warning)'
        : 'var(--accent-2)';
  }

  if (data.rhythm) {
    show('plan-rhythm-section');
    setText('plan-rhythm-exp', data.rhythm.explanation || '');
    setText('plan-yi', `宜：${(data.rhythm.yi || []).join('、')}`);
    setText('plan-ji', `忌：${(data.rhythm.ji || []).join('、')}`);
  } else {
    hide('plan-rhythm-section');
  }

  setText('plan-encouragement', data.encouragement || '');

  if (data.workout?.items?.length) {
    show('plan-workout-card');
    setText('plan-duration', data.workout.duration_min || '');
    const items = $('plan-items');
    if (items) {
      items.innerHTML = data.workout.items.map((item) => `
        <div class="plan-workout-item">
          <div class="item-name">${item.exercise_name}</div>
          <div class="item-detail">${item.sets} 组 × ${item.reps} 次 · 休息 ${item.rest_seconds}s</div>
          ${item.tips?.length ? `<div class="item-tips">💡 ${item.tips.join(' · ')}</div>` : ''}
        </div>
      `).join('');
    }
  } else {
    hide('plan-workout-card');
  }
}

async function loadStats() {
  try {
    showLoading('加载统计数据...');
    const data = await api('GET', `/stats/${DEFAULT_USER_ID}`);
    renderStats(data);
    show('stats-result');

    const weekly = data.weekly || {};
    setText('dash-stats-active-days', weekly.active_days || 0);
    setText('dash-stats-total', data.total_records_all_time || 0);
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

function renderStats(data) {
  const weekly = data.weekly || {};
  setText('stat-active-days', weekly.active_days || 0);
  setText('stat-total-exercises', weekly.total_exercises || 0);
  setText('stat-avg-effort', weekly.average_effort ?? '-');
  setText('stat-current-streak', data.streak?.current_streak ?? 0);
  setText('stat-longest-streak', data.streak?.longest_streak ?? 0);
  setText('stat-all-time', data.total_records_all_time ?? 0);

  const dist = weekly.muscle_group_distribution || [];
  const muscleCard = $('stat-muscle-card');
  const muscleDist = $('stat-muscle-dist');
  if (dist.length) {
    if (muscleCard) show('stat-muscle-card');
    if (muscleDist) {
      const max = Math.max(...dist.map((d) => d.count), 1);
      muscleDist.innerHTML = dist.map((d) => `
        <div class="muscle-bar">
          <span class="label">${d.label || d.group}</span>
          <div class="bar"><div class="bar-fill" style="width:${(d.count / max) * 100}%"></div></div>
          <span class="count">${d.count}</span>
        </div>
      `).join('');
    }
  } else if (muscleCard) {
    hide('stat-muscle-card');
  }

  const equip = weekly.preferred_equipment || [];
  const equipment = $('stat-equipment');
  if (equipment) {
    equipment.innerHTML = equip.length
      ? equip.map((e) => `<span class="equip-tag">${e}</span>`).join('')
      : '<span style="color:var(--text-muted)">暂无数据</span>';
  }
}

async function fileToDataUrl(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ''));
    reader.onerror = () => reject(new Error('读取图片失败'));
    reader.readAsDataURL(file);
  });
}

function renderVenueFengshui(result) {
  const assessment = result.assessment || result || {};
  const plan = result.plan || {};
  const available = assessment.available_equipment || [];
  const occupied = assessment.occupied_equipment || [];
  const uncertain = assessment.uncertain_equipment || [];
  const fallback = assessment.fallback_equipment || [];
  const confidence = typeof assessment.equipment_confidence === 'number'
    ? `${Math.round(assessment.equipment_confidence * 100)}%`
    : '未知';

  setText('venue-confidence-badge', confidence);

  const availableEl = $('venue-available');
  const occupiedEl = $('venue-occupied');
  const uncertainEl = $('venue-uncertain');
  const fallbackEl = $('venue-fallback');
  if (availableEl) availableEl.innerHTML = formatPills(available);
  if (occupiedEl) occupiedEl.innerHTML = formatPills(occupied, '暂无占用');
  if (uncertainEl) uncertainEl.innerHTML = formatPills(uncertain, '暂无不确定项');
  if (fallbackEl) fallbackEl.innerHTML = formatPills(fallback, '暂无替代器械');

  setText('venue-note-output', assessment.venue_note || assessment.environment_summary || '场馆风水已评估。');
  setText('venue-recommendation', assessment.venue_recommendation || '场馆气场平稳，可以按原计划推进。');
  show('venue-fengshui-result');

  if (!plan || !plan.title) {
    hide('venue-plan-result');
    hide('venue-plan-workout-card');
    return;
  }

  setText('venue-plan-tone', plan.main_copy_tone || '气象');
  setText('venue-plan-title', plan.title || '');
  setText('venue-plan-main-copy', plan.main_copy || '');
  setText('venue-plan-rhythm-exp', plan.rhythm?.explanation || '');
  setText('venue-plan-yi', `宜：${(plan.rhythm?.yi || []).join('、')}`);
  setText('venue-plan-ji', `忌：${(plan.rhythm?.ji || []).join('、')}`);
  setText('venue-plan-encouragement', plan.encouragement || '');

  if (plan.workout?.items?.length) {
    show('venue-plan-workout-card');
    setText('venue-plan-duration', plan.workout.duration_min || '');
    setText('venue-plan-target-zh', TARGET_LABELS[plan.workout.target_group] || plan.workout.target_group || '综合');
    const items = $('venue-plan-items');
    if (items) {
      items.innerHTML = plan.workout.items.map((item) => `
        <div class="plan-workout-item">
          <div class="item-name">${item.exercise_name}</div>
          <div class="item-detail">${item.sets} 组 × ${item.reps} 次 · 休息 ${item.rest_seconds}s</div>
          ${item.tips?.length ? `<div class="item-tips">💡 ${item.tips.join(' · ')}</div>` : ''}
        </div>
      `).join('');
    }
  } else {
    hide('venue-plan-workout-card');
  }

  show('venue-plan-result');
}

function renderStoredVenueFengshui() {
  const stored = getStoredVenueFengshui();
  if (stored) {
    renderVenueFengshui(stored);
  } else {
    hide('venue-fengshui-result');
    hide('venue-plan-result');
    hide('venue-plan-workout-card');
  }
}

async function analyzeVenueFengshui(event) {
  event.preventDefault();

  const fileInput = $('venue-file');
  const urlInput = val('venue-url').trim();
  const note = val('venue-note').trim();
  let imageUrl = urlInput;

  try {
    if (fileInput && fileInput.files && fileInput.files[0]) {
      imageUrl = await fileToDataUrl(fileInput.files[0]);
    }

    if (!imageUrl && !note) {
      toast('请上传照片、填写照片 URL，或者输入一句现场补充。', 'error');
      return;
    }

    showLoading('正在查看场馆风水...');
    const result = await api('POST', '/multimodal/venue-fengshui', {
      user_id: DEFAULT_USER_ID,
      image_url: imageUrl || null,
      user_note: note || null,
    });
    setStoredVenueFengshui(result);
    renderVenueFengshui(result);
    toast('场馆风水已记录，不影响今日计划。', 'success');
    switchView('venue');
  } catch (err) {
    toast(err.message, 'error');
  } finally {
    hideLoading();
  }
}

function clearVenueFengshui() {
  setStoredVenueFengshui(null);
  hide('venue-fengshui-result');
  hide('venue-plan-result');
  hide('venue-plan-workout-card');
  $('venue-form')?.reset();
  toast('场馆风水已清除', 'info');
}

document.addEventListener('DOMContentLoaded', () => {
  syncDefaultUserId();
  loadDashboard();
  renderStoredVenueFengshui();
});
