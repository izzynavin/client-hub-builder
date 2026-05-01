// Weekly page patcher — wires next-meeting card, clears + repopulates topics/asks/recap from extras.
(function () {
  const data = window.HUB_DATA || {};
  const wm = data.weeklyMeeting;
  const topics = data.weeklyTopics || [];
  const asks = data.weeklyAsks || [];
  const shipped = data.weeklyShipped || [];
  const biggestWin = data.weeklyBiggestWin || '';

  if (wm) {
    const callInfo = document.querySelector('.call-info');
    if (callInfo) {
      const h2 = callInfo.querySelector('h2');
      if (h2 && wm.nextTimeLabel) h2.textContent = wm.nextTimeLabel;
      const eyebrow = callInfo.querySelector('.eyebrow');
      if (eyebrow && wm.title) eyebrow.textContent = wm.title;
      const desc = callInfo.querySelector('p');
      if (desc && wm.cadence) desc.textContent = wm.cadence;
      const buttons = callInfo.querySelectorAll('.call-actions a');
      if (buttons[0] && wm.calendarLink) { buttons[0].href = wm.calendarLink; buttons[0].setAttribute('target', '_blank'); }
      if (buttons[1] && wm.zoomUrl) { buttons[1].href = wm.zoomUrl; buttons[1].setAttribute('target', '_blank'); }
    }
  }

  const topicsList = document.getElementById('topicsList');
  if (topicsList) {
    topicsList.innerHTML = '';
    if (topics.length === 0) {
      topicsList.insertAdjacentHTML('beforeend',
        '<li style="display:block; color: var(--muted); font-style: italic;">Topics will appear here once added to the per-client extras file.</li>');
    } else {
      topics.forEach((t, i) => {
        const bulletsHtml = (t.bullets || []).map(b => '<li>' + b + '</li>').join('');
        topicsList.insertAdjacentHTML('beforeend',
          '<li><div class="marker topic">' + (i + 1) + '</div>' +
          '<div style="flex:1;"><div class="item-title">' + t.title + '</div>' +
          (bulletsHtml ? '<ul class="sub-bullets">' + bulletsHtml + '</ul>' : '') +
          (t.project ? '<div class="item-context">Project: <b>' + t.project + '</b></div>' : '') +
          '</div></li>');
      });
    }
  }
  const topicsBadge = document.querySelector('.agenda-card.topics .badge');
  if (topicsBadge) topicsBadge.textContent = topics.length + ' topic' + (topics.length === 1 ? '' : 's');

  const asksList = document.getElementById('asksList');
  if (asksList) {
    asksList.innerHTML = '';
    asks.forEach((a, i) => {
      const bulletsHtml = (a.bullets || []).map(b => '<li>' + b + '</li>').join('');
      asksList.insertAdjacentHTML('beforeend',
        '<li><div class="marker ask">' + (i + 1) + '</div>' +
        '<div style="flex:1;"><div class="item-title">' + a.title + '</div>' +
        (bulletsHtml ? '<ul class="sub-bullets">' + bulletsHtml + '</ul>' : '') +
        '</div></li>');
    });
  }
  const asksBadge = document.querySelector('.agenda-card.asks .badge');
  if (asksBadge) asksBadge.textContent = asks.length + ' item' + (asks.length === 1 ? '' : 's');

  const recapList = document.getElementById('recapList');
  if (recapList) {
    recapList.innerHTML = '';
    shipped.forEach(line => {
      recapList.insertAdjacentHTML('beforeend',
        '<li><div class="marker recap">✓</div>' +
        '<div style="flex:1;"><div class="item-title" style="font-weight: 500;">' + line + '</div></div></li>');
    });
  }
  const recapBadge = document.querySelector('.agenda-card.recap .badge');
  if (recapBadge) recapBadge.textContent = shipped.length + ' completed';

  const recapCard = document.querySelector('.agenda-card.recap');
  if (recapCard) {
    const winCard = recapCard.querySelector('.card');
    if (winCard) {
      if (biggestWin) {
        winCard.style.display = '';
        const winText = winCard.querySelector('.text-sm');
        if (winText) winText.innerHTML = '<b><i data-lucide="target"></i> Biggest win:</b> ' + biggestWin;
        if (window.lucide) window.lucide.createIcons();
      } else { winCard.style.display = 'none'; }
    }
  }
  if (wm && wm.lastMeetingDate) {
    document.querySelectorAll('.eyebrow').forEach(e => {
      if (e.textContent.includes('After the call')) {
        const d = new Date(wm.lastMeetingDate + 'T12:00:00');
        e.textContent = 'After the call · ' + d.toLocaleDateString('en-US', { month: 'long', day: 'numeric' });
      }
    });
  }
})();
