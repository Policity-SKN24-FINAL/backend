function getAuthToken() { return localStorage.getItem('access_token') || ''; }

function getUserId() {
    var token = getAuthToken();
    if (!token) return null;
    try {
        var payload = JSON.parse(atob(token.split('.')[1]));
        return payload.user_id || payload.sub || null;
    } catch (_) { return null; }
}

var cardIdParam = new URLSearchParams(window.location.search).get('card');
var sessionIdParam = new URLSearchParams(window.location.search).get('session');

var lastSentMessage = '';

// ---- text selection → floating copy button ----
var selCopyBtn = document.getElementById('selCopyBtn');
var quoteBar = document.getElementById('quoteBar');
var quoteBarText = document.getElementById('quoteBarText');
var quotedText = '';

document.addEventListener('mouseup', function (e) {
    // Don't trigger when clicking the copy button itself
    if (e.target.closest('#selCopyBtn')) return;

    setTimeout(function () {
        var sel = window.getSelection();
        var text = sel ? sel.toString().trim() : '';

        if (text.length > 0) {
            var range = sel.getRangeAt(0).getBoundingClientRect();
            selCopyBtn.style.top = (range.top + window.scrollY - selCopyBtn.offsetHeight - 8) + 'px';
            selCopyBtn.style.left = (range.left + range.width / 2 - selCopyBtn.offsetWidth / 2) + 'px';
            selCopyBtn.classList.add('visible');
            selCopyBtn._pendingText = text;
        } else {
            selCopyBtn.classList.remove('visible');
        }
    }, 10);
});

// Hide copy button when clicking elsewhere
document.addEventListener('mousedown', function (e) {
    if (!e.target.closest('#selCopyBtn')) {
        selCopyBtn.classList.remove('visible');
    }
});

// Copy button clicked → populate quote bar
selCopyBtn.addEventListener('click', function () {
    quotedText = selCopyBtn._pendingText || '';
    if (!quotedText) return;
    quoteBarText.textContent = quotedText;
    quoteBar.classList.add('visible');
    selCopyBtn.classList.remove('visible');
    window.getSelection().removeAllRanges();
    document.getElementById('chatInput').focus();
});

// Dismiss quote bar
document.getElementById('quoteBarDismiss').addEventListener('click', function () {
    quotedText = '';
    quoteBarText.textContent = '';
    quoteBar.classList.remove('visible');
});

// ---- delete modal ----
var deleteModal = document.getElementById('deleteModal');
var pendingDeleteItem = null;
var pendingDeleteSessionId = null;

function openDeleteModal(item, sessionId) {
    pendingDeleteItem = item;
    pendingDeleteSessionId = sessionId;
    deleteModal.style.display = 'flex';
}

function closeDeleteModal() {
    pendingDeleteItem = null;
    pendingDeleteSessionId = null;
    deleteModal.style.display = 'none';
}

document.getElementById('deleteModalCancel').addEventListener('click', closeDeleteModal);

document.getElementById('deleteModalConfirm').addEventListener('click', function () {
    var item = pendingDeleteItem;
    var sessionId = pendingDeleteSessionId;
    closeDeleteModal();
    if (!sessionId) {
        if (item) item.remove();
        return;
    }
    fetch('/api/chatbot/history/' + sessionId + '/', {
        method: 'DELETE',
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'Authorization': 'Bearer ' + getAuthToken()
        },
    })
        .then(function () {
            if (item) item.remove();
            currentSessionId = null;
            isNewChat = true;
            CardPanel.close();
            detailCol.classList.add('d-none');
            updateLayout();
            var body = document.getElementById('chatBody');
            body.innerHTML = '';
            var defaultMsg = document.createElement('div');
            defaultMsg.className = 'msg bot';
            defaultMsg.id = 'defaultBotMsg';
            defaultMsg.innerHTML =
                '<div class="pixframe" style="width:40px;height:40px;">' +
                '<div class="imgslot"><img src="/static/assets/poli_profile.png" alt=""></div>' +
                '</div>' +
                '<div class="end">' +
                '<div class="bubble"></div>' +
                '<div class="meta" id="defaultBotMsgMeta">' + getTime() + '</div>' +
                '</div>';
            body.appendChild(defaultMsg);
            fetchRecommendations();
        })
        .catch(function (err) { console.error('대화를 삭제하지 못했어요.', err); });
});

// Close modal when clicking the backdrop
deleteModal.addEventListener('click', function (e) {
    if (e.target === deleteModal) closeDeleteModal();
});


// ---- history list: load from server, select, delete (delegated) ----
var currentSessionId = null;

function formatHistoryDate(isoString) {
    var d = new Date(isoString);
    var now = new Date();
    var sameDay = d.toDateString() === now.toDateString();
    var yest = new Date(now); yest.setDate(now.getDate() - 1);
    var hh = d.getHours(); var mm = String(d.getMinutes()).padStart(2, '0');
    var ampm = hh < 12 ? '오전' : '오후'; var h12 = hh % 12 || 12;
    var timeStr = ampm + ' ' + h12 + ':' + mm;
    if (sameDay) return '오늘 ' + timeStr;
    if (d.toDateString() === yest.toDateString()) return '어제 ' + timeStr;
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일';
}

function renderHistoryList(sessions) {
    var list = document.getElementById('historyList');
    list.innerHTML = '';
    sessions.forEach(function (s) {
        var item = document.createElement('div');
        item.className = 'history-item' + (s.chat_session_id === currentSessionId ? ' active' : '');
        item.setAttribute('data-session-id', s.chat_session_id);
        item.innerHTML =
            // '<i class="bi bi-chat-left-text history-ic"></i>' +
            '<div class="history-info">' +
            '<div class="history-name"></div>' +
            '<div class="history-date">' + formatHistoryDate(s.updated_at) + '</div>' +
            '</div>' +
            '<div class="history-actions">' +
            '<button class="history-edit" title="제목 수정" aria-label="대화 제목 수정"><i class="bi bi-pencil"></i></button>' +
            '<button class="history-del" title="삭제" aria-label="대화 삭제"><i class="bi bi-trash3"></i></button>' +
            '</div>';
        item.querySelector('.history-name').textContent = s.session_title;
        list.appendChild(item);
    });
}

function fetchHistoryList() {
    fetch('/api/chatbot/history/', {
        method: 'GET',
        headers: { 'Authorization': 'Bearer ' + getAuthToken() },
    })
        .then(function (res) { return res.json(); })
        .then(function (data) { renderHistoryList(data.sessions || []); })
        .catch(function (err) { console.error('대화 목록을 불러오지 못했어요.', err); });
}

function renderHistoryCardItems(card) {
    var item = document.createElement('div');
    item.className = 'reco-item' + (card.is_selected ? ' selected' : '');
    item.setAttribute('data-card-id', card.card_id);
    item.setAttribute('data-chat-msg-card-id', card.chat_msg_card_id || '');
    RECO_CARD_STORE[card.card_id] = card;
    item.innerHTML =
        '<div class="num">' + (card.type === 'policy' ? '정책' : card.type === 'news' ? '뉴스' : card.type) + '</div>' +
        '<div class="sum-category m-0">' + card.category_name + '</div>' +
        '<div><div class="rt">' + card.card_title + '</div><div class="rd">' + (card.intro || '') + '</div></div>';
    bindRecoItem(item);
    return item;
}

function loadSessionMessages(sessionId, user_id) {
    var url = '/api/chatbot/history/' + sessionId + '/';
    if (user_id) url += '?user_id=' + encodeURIComponent(user_id);
    fetch(url, {
        method: 'GET',
        headers: { 'Authorization': 'Bearer ' + getAuthToken() },
    })
        .then(function (res) {
            if (!res.ok) throw new Error('session_not_found');
            return res.json();
        })
        .then(function (data) {
            currentSessionId = data.chat_session_id;
            isNewChat = false;
            var body = document.getElementById('chatBody');
            body.innerHTML = '';

            var messages = data.messages || [];
            if (!messages.length) {
                appendBotMsg('이전 대화 내용을 불러올 수 없어요. 새로운 질문을 입력해 주세요 😊');
            }
            messages.forEach(function (msg) {
                if (msg.input) appendUserMsg(msg.input);
                if (msg.output) appendBotMsg(msg.output);
                if (msg.cards && msg.cards.length) {
                    var card = document.createElement('article');
                    card.className = 'panel-card reco p-1';
                    card.id = 'recoCard';
                    card.innerHTML =
                        '<div class="reco-in">' +
                        '<div class="reco-title"><span class="spark">✦</span>폴리의 카드<span class="spark">✦</span></div>' +
                        '<div class="reco-items"></div>' +
                        '</div>';
                    var wrap = card.querySelector('.reco-items');
                    msg.cards.forEach(function (c) { wrap.appendChild(renderHistoryCardItems(c)); });
                    body.appendChild(card);
                }
            });
            body.scrollTop = body.scrollHeight;

            document.querySelectorAll('#historyList .history-item').forEach(function (x) {
                x.classList.toggle('active', x.getAttribute('data-session-id') === String(sessionId));
            });
        })
        .catch(function (err) {
            console.error('대화 내용을 불러오지 못했어요.', err);
            showNotFoundModal(
                '대화를 찾을 수 없어요',
                '요청하신 대화 세션이 존재하지 않거나\n삭제된 세션이에요.\n\n새로운 대화를 시작해 주세요!'
            );
        });
}

function startRenameSession(item) {
    var nameEl = item.querySelector('.history-name');
    var currentTitle = nameEl.textContent;
    var input = document.createElement('input');
    input.type = 'text';
    input.value = currentTitle;
    input.maxLength = 100;
    input.className = 'history-rename-input';
    input.addEventListener('click', function (e) { e.stopPropagation(); });
    nameEl.replaceWith(input);
    input.focus();
    input.select();

    function commitRename() {
        var newTitle = input.value.trim();
        var newNameEl = document.createElement('div');
        newNameEl.className = 'history-name';
        newNameEl.textContent = newTitle || currentTitle;
        input.replaceWith(newNameEl);
        if (newTitle && newTitle !== currentTitle) {
            var sessionId = item.getAttribute('data-session-id');
            fetch('/api/chatbot/history/' + sessionId + '/', {
                method: 'PATCH',
                headers: {
                    'Authorization': 'Bearer ' + getAuthToken(),
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: JSON.stringify({ session_title: newTitle }),
            }).catch(function (err) {
                console.error('제목 수정 실패', err);
                newNameEl.textContent = currentTitle;
            });
        }
    }

    input.addEventListener('blur', commitRename);
    input.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { input.blur(); }
        if (e.key === 'Escape') { input.value = currentTitle; input.blur(); }
    });
}

document.getElementById('historyList').addEventListener('click', function (e) {
    var editBtn = e.target.closest('.history-edit');
    var delBtn = e.target.closest('.history-del');
    var item = e.target.closest('.history-item');
    if (editBtn) {
        e.stopPropagation();
        if (item) startRenameSession(item);
        return;
    }
    if (delBtn) {
        e.stopPropagation();
        openDeleteModal(item, item ? item.getAttribute('data-session-id') : null);
        return;
    }
    if (item) {
        var sessionId = item.getAttribute('data-session-id');
        document.querySelectorAll('#historyList .history-item').forEach(function (x) { x.classList.remove('active'); });
        item.classList.add('active');
        loadSessionMessages(sessionId, getUserId());
        CardPanel.close();
        updateLayout();
    }
});

fetchHistoryList();

// ---- history column toggle ----
var historyCol = document.getElementById('historyCol');
var chatCol = document.getElementById('chatCol');
var detailCol = document.getElementById('detailCol');

function updateLayout() {
    var historyVisible = !historyCol.classList.contains('collapsed');
    var detailVisible = !detailCol.classList.contains('d-none');

    chatCol.classList.remove('col-lg-12', 'col-lg-10', 'col-lg-8', 'col-lg-7', 'col-lg-6');
    detailCol.classList.remove('col-lg-5', 'col-lg-4');

    if (historyVisible && !detailVisible) {
        chatCol.classList.add('col-lg-10');
    } else if (historyVisible && detailVisible) {
        chatCol.classList.add('col-lg-6');
        detailCol.classList.add('col-lg-4');
    } else if (!historyVisible && !detailVisible) {
        chatCol.classList.add('col-lg-12');
    } else {
        chatCol.classList.add('col-lg-7');
        detailCol.classList.add('col-lg-5');
    }
}

document.getElementById('historyToggleBtn').addEventListener('click', function () {
    historyCol.classList.toggle('collapsed');
    updateLayout();
});

updateLayout();

// ---- new chat button ----
var isNewChat = false;

document.getElementById('newChatBtn').addEventListener('click', function () {
    // strip query parameters
    window.history.replaceState({}, document.title, window.location.pathname);
    cardIdParam = null;
    document.querySelectorAll('#historyList .history-item').forEach(function (x) { x.classList.remove('active'); });

    var body = document.getElementById('chatBody');
    body.innerHTML = '';

    // Restore the initial greeting message exactly as it appears on fresh page load
    var defaultMsg = document.createElement('div');
    defaultMsg.className = 'msg bot';
    defaultMsg.id = 'defaultBotMsg';
    defaultMsg.innerHTML =
        '<div class="pixframe" style="width:40px;height:40px;">' +
        '<div class="imgslot"><img src="/static/assets/poli_profile.png" alt=""></div>' +
        '</div>' +
        '<div class="end">' +
        '<div class="bubble"></div>' +
        '<div class="meta" id="defaultBotMsgMeta">' + getTime() + '</div>' +
        '</div>';
    body.appendChild(defaultMsg);

    currentSessionId = null;
    isNewChat = true;
    fetchRecommendations();
});

// ---- card recommendations ----
var RECO_ICONS = ['house', 'news', 'bldg', 'job', 'edu'];

function ensureRecoCard() {
    var card = document.getElementById('recoCard');
    if (card) return card;
    var body = document.getElementById('chatBody');
    card = document.createElement('article');
    card.className = 'panel-card reco p-1';
    card.id = 'recoCard';
    card.innerHTML =
        '<div class="reco-in">' +
        '<div class="reco-title"><span class="spark">✦</span>폴리의 추천 카드<span class="spark">✦</span></div>' +
        '<div class="reco-items" id="recoItems"></div>' +
        '</div>';
    body.appendChild(card);
    return card;
}

var RECO_CARD_STORE = {};
var recoCardIds = [];
var selectedRecoCardId = null;
// var recoMessage = '오늘의 카드 추천이야. 뭐든지 물어봐! 😊';
var recoMessage = '';

function renderRecoItems(cards) {
    console.log("renderRecoItems cards-", cards)
    ensureRecoCard();
    recoCardIds = cards.map(function (c) { return c.card_id; });
    selectedRecoCardId = null;
    var wrap = document.getElementById('recoItems');
    wrap.innerHTML = '';
    cards.forEach(function (card, i) {
        var item = document.createElement('div');
        item.className = 'reco-item';
        item.setAttribute('data-policy', card.card_title);
        item.setAttribute('data-category', card.category_id || '');
        item.setAttribute('data-type', card.type || 'policy');
        item.setAttribute('data-card-id', card.card_id);
        item.setAttribute('data-chat-msg-card-id', card.chat_msg_card_id || '');
        RECO_CARD_STORE[card.card_id] = card;
        item.innerHTML =
            // '<div class="num">' + String(i + 1).padStart(2, '0') + '</div>' +
            '<div class="num">' + (card.type === 'policy' ? '정책' : card.type === 'news' ? '뉴스' : card.type) + '</div>' +        // '<div class="pixframe" style="width:50px;height:50px;"><div class="imgslot">' + (RECO_ICONS[i % RECO_ICONS.length]) + '</div></div>' +
            // '<div class="pixframe" style="width:50px;height:50px;"><div class="sum-category m-0">' + card.category_name + '</div></div>' +
            '<div class="sum-category m-0">' + card.category_name + '</div>' +
            '<div><div class="rt">' + card.card_title + '</div><div class="rd">' + (card.intro || '') + '</div></div>';
        wrap.appendChild(item);
        bindRecoItem(item);
    });
}

function fetchRecommendations() {
    showRecoSkeleton();
    // TODO: replace dummy request body once real session data is wired up
    fetch('/api/chatbot/recommendations/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
            'Authorization': 'Bearer ' + getAuthToken()
        },
        body: JSON.stringify({ last_20_msgs: null }),
    })
        .then(function (res) { return res.json(); })
        .then(function (data) {
            currentSessionId = null;
            isNewChat = true;
            var msgEl = document.querySelector('#defaultBotMsg .bubble');
            if (data.message) {
                recoMessage = data.message;
                if (msgEl) msgEl.textContent = data.message;
            } else {
                recoMessage = '오늘의 카드 추천이야. 뭐든지 물어봐! 😊';
                if (msgEl) msgEl.textContent = recoMessage;
            }

            renderRecoItems(data.cards || []);
        })
        .catch(function (err) {
            console.error('추천 카드를 불러오지 못했어요.', err);
            var msgEl = document.querySelector('#defaultBotMsg .bubble');
            if (msgEl) msgEl.textContent = '추천 카드를 불러오지 못했어요. 다시 시도해줘! 😅';
            var wrap = document.getElementById('recoItems');
            if (wrap) wrap.innerHTML = '';
        });
}

// ---- nav dropdown ----
document.querySelectorAll('.nav-dropdown').forEach(function (dd) {
    dd.addEventListener('click', function () { dd.classList.toggle('open'); });
});

// ---- nav toggle (mobile) ----
document.querySelector('.nav-toggle').addEventListener('click', function () {
    document.querySelector('.main-nav').classList.toggle('open');
});

// ---- category select ----
document.querySelectorAll('#catList .cat').forEach(function (c) {
    c.addEventListener('click', function () {
        document.querySelectorAll('#catList .cat').forEach(function (x) { x.classList.remove('active'); });
        c.classList.add('active');
    });
});

// ---- contact list toggle ----
var contactToggleBtn = document.getElementById('contactToggle');
if (contactToggleBtn) {
    contactToggleBtn.addEventListener('click', function () {
        this.classList.toggle('open');
        document.getElementById('contactList').classList.toggle('open');
    });
}

// ---- detail tabs ----
document.querySelectorAll('#tabs .tab').forEach(function (t, i) {
    t.addEventListener('click', function () {
        document.querySelectorAll('#tabs .tab').forEach(function (x) { x.classList.remove('active'); });
        document.querySelectorAll('.tab-panel').forEach(function (p) { p.classList.remove('active'); });
        t.classList.add('active');
        var panel = document.getElementById('tabPanel' + i);
        if (panel) { panel.style.display = ''; panel.classList.add('active'); }
    });
});

// ---- recommendation -> deliver full card data to the detail panel ----
function bindRecoItem(r) {
    r.addEventListener('click', function () {
        // Mark selected item, clear others
        document.querySelectorAll('.reco-item').forEach(function (x) { x.classList.remove('active'); });
        r.classList.add('active');

        var cardId = r.getAttribute('data-card-id');
        var card = RECO_CARD_STORE[cardId];
        if (!card) return;

        var chatMsgCardId = r.getAttribute('data-chat-msg-card-id');
        if (chatMsgCardId) {
            fetch('/api/chatbot/cards/' + chatMsgCardId + '/select/', {
                method: 'PATCH',
                headers: {
                    'X-CSRFToken': getCsrfToken(),
                    'Authorization': 'Bearer ' + getAuthToken()
                },
            }).catch(function (err) { console.error('카드 선택을 저장하지 못했어요.', err); });
        } else {
            selectedRecoCardId = r.getAttribute('data-card-id');
        }

        CardPanel.open(cardId, getAuthToken());
        detailCol.classList.remove('d-none');
        updateLayout();
    });
}

if (sessionIdParam) {
    var defaultBotMsgEl = document.getElementById('defaultBotMsg');
    if (defaultBotMsgEl) defaultBotMsgEl.style.display = 'none';
    var recoCardEl = document.getElementById('recoCard');
    if (recoCardEl) recoCardEl.style.display = 'none';
    loadSessionMessages(sessionIdParam, getUserId());
} else if (!cardIdParam) {
    var metaEl = document.getElementById('defaultBotMsgMeta');
    if (metaEl) metaEl.textContent = getTime();
    fetchRecommendations();
} else {
    var defaultBotMsgEl = document.getElementById('defaultBotMsg');
    if (defaultBotMsgEl) defaultBotMsgEl.style.display = 'none';
    var recoCardEl = document.getElementById('recoCard');
    if (recoCardEl) recoCardEl.style.display = 'none';
    isNewChat = true;
    currentSessionId = null;

    appendBotMsg('안녕하세요! 카드에 대해 궁금한 점을 물어보세요 😊');

    // fetch card data and render it as a single reco card in the chat
    fetch('/cards/api/' + cardIdParam + '/', {
        headers: (function () {
            var h = { 'Content-Type': 'application/json' };
            var token = getAuthToken();
            if (token) h['Authorization'] = 'Bearer ' + token;
            return h;
        })()
    })
        .then(function (res) {
            if (!res.ok) throw new Error('card_not_found');
            return res.json();
        })
        .then(function (card) {
            RECO_CARD_STORE[card.card_id] = card;

            var item = document.createElement('div');
            item.className = 'reco-item active';
            item.setAttribute('data-card-id', card.card_id);
            item.setAttribute('data-chat-msg-card-id', '');
            item.setAttribute('data-policy', card.card_title);
            item.setAttribute('data-category', card.category_id || '');
            item.setAttribute('data-type', card.type || 'policy');
            item.innerHTML =
                '<div class="num">' + (card.type === 'news' ? '뉴스' : '정책') + '</div>' +
                '<div class="sum-category m-0">' + (card.category_name || '') + '</div>' +
                '<div><div class="rt">' + card.card_title + '</div>' +
                '<div class="rd">' + (card.intro || '') + '</div></div>';
            bindRecoItem(item);

            var wrap = document.createElement('article');
            wrap.className = 'panel-card reco p-1';
            wrap.innerHTML =
                '<div class="reco-in">' +
                '<div class="reco-title"><span class="spark">✦</span>대화 중인 카드<span class="spark">✦</span></div>' +
                '<div class="reco-items"></div>' +
                '</div>';
            wrap.querySelector('.reco-items').appendChild(item);
            document.getElementById('chatBody').appendChild(wrap);
            document.getElementById('chatBody').scrollTop = document.getElementById('chatBody').scrollHeight;

            CardPanel.open(cardIdParam, getAuthToken());
            detailCol.classList.remove('d-none');
            updateLayout();
        })
        .catch(function (err) {
            console.error('카드 정보를 불러오지 못했어요.', err);
            showNotFoundModal(
                '카드를 찾을 수 없어요',
                '요청하신 카드가 존재하지 않거나\n더 이상 제공되지 않는 카드예요.\n\n새로운 대화를 시작해 주세요!'
            );
        });
}

// ---- close detail ----
document.getElementById('detailClose').addEventListener('click', function () {
    detailCol.classList.add('d-none');
    updateLayout();
});


function fetchAndRenderChatRecoCards(cardIds) {
    var token = getAuthToken();
    Promise.all(cardIds.map(function (id) {
        return fetch('/cards/api/' + id + '/', {
            headers: (function () {
                var h = { 'Content-Type': 'application/json' };
                if (token) h['Authorization'] = 'Bearer ' + token;
                return h;
            })()
        }).then(function (res) { return res.json(); });
    })).then(function (cards) {
        var body = document.getElementById('chatBody');
        var wrap = document.createElement('article');
        wrap.className = 'panel-card reco p-1';
        wrap.innerHTML =
            '<div class="reco-in">' +
            '<div class="reco-title"><span class="spark">✦</span>폴리의 추천 카드<span class="spark">✦</span></div>' +
            '<div class="reco-items"></div>' +
            '</div>';
        var itemsWrap = wrap.querySelector('.reco-items');
        cards.forEach(function (card) {
            if (!card || !card.card_id) return;
            RECO_CARD_STORE[card.card_id] = card;
            var item = document.createElement('div');
            item.className = 'reco-item';
            item.setAttribute('data-card-id', card.card_id);
            item.setAttribute('data-chat-msg-card-id', '');
            item.setAttribute('data-policy', card.card_title);
            item.setAttribute('data-category', card.category_id || '');
            item.setAttribute('data-type', card.type || 'policy');
            item.innerHTML =
                '<div class="num">' + (card.type === 'news' ? '뉴스' : '정책') + '</div>' +
                '<div class="sum-category m-0">' + (card.category_name || '') + '</div>' +
                '<div><div class="rt">' + card.card_title + '</div><div class="rd">' + (card.intro || '') + '</div></div>';
            bindRecoItem(item);
            itemsWrap.appendChild(item);
        });
        body.appendChild(wrap);
        body.scrollTop = body.scrollHeight;
    }).catch(function (err) { console.error('추천 카드를 불러오지 못했어요.', err); });
}

// ---- chat send ----
function getTime() {
    var now = new Date();
    var hh = now.getHours(); var mm = String(now.getMinutes()).padStart(2, '0');
    var ampm = hh < 12 ? '오전' : '오후'; var h12 = hh % 12 || 12;
    return ampm + ' ' + h12 + ':' + mm;
}

function appendUserMsg(text, quote) {
    var body = document.getElementById('chatBody');
    var msg = document.createElement('div');
    msg.className = 'msg me';
    var _gender = (typeof localStorage !== 'undefined' && localStorage.getItem('policity_gender')) || 'male';
    var _avatarSrc = { male: '/static/assets/boy.png', female: '/static/assets/girl.png', other: '/static/assets/poli_profile.png' }[_gender] || '/static/assets/boy.png';
    msg.innerHTML = '<div class="pixframe" style="width:40px;height:40px;"><div class="imgslot"><img src="' + _avatarSrc + '" alt="프로필" style="width:100%;height:100%;object-fit:cover;object-position:top;"></div></div>'
        + '<div class="end"><div class="bubble"></div><div class="meta">' + getTime() + '</div></div>';
    var bubble = msg.querySelector('.bubble');
    if (quote) {
        var ref = document.createElement('div');
        ref.className = 'quote-ref';
        ref.textContent = quote;
        bubble.appendChild(ref);
    }
    var textNode = document.createElement('span');
    textNode.textContent = text;
    bubble.appendChild(textNode);
    body.appendChild(msg);
    body.scrollTop = body.scrollHeight;
    return msg;
}

function appendBotMsg(text) {
    var body = document.getElementById('chatBody');
    var msg = document.createElement('div');
    msg.className = 'msg bot';
    msg.innerHTML = '<div class="pixframe" style="width:40px;height:40px;"><div class="imgslot"><img src="/static/assets/poli_profile.png" alt="폴리" style="width:100%;height:100%;object-fit:cover;"></div></div>'
        + '<div class="end"><div class="name">폴리</div><div class="bubble"></div><div class="meta">' + getTime() + '</div></div>';
    msg.querySelector('.bubble').textContent = text;
    body.appendChild(msg);
    body.scrollTop = body.scrollHeight;
}

function appendBotErrorMsg(userMsgEl) {
    if (userMsgEl && userMsgEl.parentNode) userMsgEl.parentNode.removeChild(userMsgEl);
    var body = document.getElementById('chatBody');
    var msg = document.createElement('div');
    msg.className = 'msg bot';
    msg.innerHTML =
        '<div class="pixframe" style="width:40px;height:40px;"><div class="imgslot"><img src="/static/assets/poli_profile.png" alt="폴리" style="width:100%;height:100%;object-fit:cover;"></div></div>' +
        '<div class="end"><div class="name">폴리</div>' +
        '<div class="bubble error-bubble">' +
        '<span>오류가 발생했어요. 잠시 후 다시 시도해줘!</span>' +
        '<button class="retry-btn" type="button">다시 시도</button>' +
        '</div>' +
        '<div class="meta">' + getTime() + '</div></div>';
    msg.querySelector('.retry-btn').addEventListener('click', function () {
        msg.remove();
        var input = document.getElementById('chatInput');
        input.value = lastSentMessage;
        input.dispatchEvent(new Event('input'));
        sendMsg();
    });
    body.appendChild(msg);
    body.scrollTop = body.scrollHeight;
}

function showTypingIndicator() {
    var body = document.getElementById('chatBody');
    var el = document.createElement('div');
    el.className = 'typing-indicator';
    el.id = 'typingIndicator';
    el.innerHTML =
        '<div class="pixframe" style="width:40px;height:40px;">' +
        '<div class="imgslot"><img src="/static/assets/poli_profile.png" alt="폴리" style="width:100%;height:100%;object-fit:cover;"></div>' +
        '</div>' +
        '<div class="end">' +
        '<div class="name">폴리</div>' +
        '<div class="typing-bubble">' +
        '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>' +
        '</div>' +
        '</div>';
    body.appendChild(el);
    body.scrollTop = body.scrollHeight;
}

function hideTypingIndicator() {
    var el = document.getElementById('typingIndicator');
    if (el) el.remove();
}

function setSendDisabled(disabled) {
    var btn = document.getElementById('sendBtn');
    var input = document.getElementById('chatInput');
    btn.disabled = disabled;
    input.disabled = disabled;
    if (disabled) {
        btn.setAttribute('aria-busy', 'true');
    } else {
        btn.removeAttribute('aria-busy');
        input.focus();
    }
}

function recoSkeletonHTML() {
    return '<div class="reco-skeleton">' +
        '<div class="sk sk-badge"></div>' +
        '<div class="sk sk-pill"></div>' +
        '<div class="sk-lines"><div class="sk sk-line-t"></div><div class="sk sk-line-d"></div></div>' +
        '</div>';
}

function showRecoSkeleton() {
    ensureRecoCard();
    var wrap = document.getElementById('recoItems');
    if (wrap) {
        wrap.innerHTML = recoSkeletonHTML() + recoSkeletonHTML() + recoSkeletonHTML();
    }
    var bubble = document.querySelector('#defaultBotMsg .bubble');
    if (bubble) {
        bubble.innerHTML = '<div class="typing-bubble" style="background:transparent;border:none;padding:4px 0;">' +
            '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>' +
            '</div>';
    }
}

// ---- not-found modal ----
var notFoundModal = document.getElementById('notFoundModal');

function showNotFoundModal(title, msg) {
    document.getElementById('notFoundModalTitle').textContent = title;
    document.getElementById('notFoundModalMsg').textContent = msg;
    notFoundModal.style.display = 'flex';
}

function closeNotFoundModal() {
    notFoundModal.style.display = 'none';
    window.history.replaceState({}, document.title, window.location.pathname);
    cardIdParam = null;
    document.querySelectorAll('#historyList .history-item').forEach(function (x) { x.classList.remove('active'); });
    var body = document.getElementById('chatBody');
    body.innerHTML = '';
    var defaultMsg = document.createElement('div');
    defaultMsg.className = 'msg bot';
    defaultMsg.id = 'defaultBotMsg';
    defaultMsg.innerHTML =
        '<div class="pixframe" style="width:40px;height:40px;">' +
        '<div class="imgslot"><img src="/static/assets/poli_profile.png" alt=""></div>' +
        '</div>' +
        '<div class="end">' +
        '<div class="bubble"></div>' +
        '<div class="meta" id="defaultBotMsgMeta">' + getTime() + '</div>' +
        '</div>';
    body.appendChild(defaultMsg);
    currentSessionId = null;
    isNewChat = true;
    fetchRecommendations();
}

document.getElementById('notFoundModalConfirm').addEventListener('click', closeNotFoundModal);
notFoundModal.addEventListener('click', function (e) {
    if (e.target === notFoundModal) closeNotFoundModal();
});

function getCsrfToken() {
    var name = 'csrftoken';
    var cookies = document.cookie.split(';');
    for (var i = 0; i < cookies.length; i++) {
        var c = cookies[i].trim();
        if (c.startsWith(name + '=')) return decodeURIComponent(c.slice(name.length + 1));
    }
    return '';
}

function sendMsg() {
    var input = document.getElementById('chatInput');
    var text = input.value.trim();
    if (!text) return;
    if (text.length > MAX_LEN) {
        inputError.style.display = 'inline';
        inputError.textContent = '입력은 500자 이내로 작성해 주세요.';
        ciRow.style.borderColor = 'var(--color-danger, #d94f4f)';
        input.focus();
        return;
    }
    if (!/[가-힣ㄱ-ㅎㅏ-ㅣ]/.test(text)) {
        inputError.style.display = 'inline';
        inputError.textContent = '한국어로 질문해 주세요.';
        ciRow.style.borderColor = 'var(--color-danger, #d94f4f)';
        input.focus();
        return;
    }
    inputError.style.display = 'none';
    ciRow.style.borderColor = '';
    charCounter.textContent = '0 / ' + MAX_LEN;
    charCounter.style.color = 'var(--text-placeholder)';
    input.value = '';
    input.style.height = 'auto';

    lastSentMessage = text;
    var wasNewChat = isNewChat;
    isNewChat = false;

    var currentQuote = quotedText;
    // Clear quote bar
    if (currentQuote) {
        quotedText = '';
        quoteBarText.textContent = '';
        quoteBar.classList.remove('visible');
    }

    var userMsgEl = appendUserMsg(text, currentQuote);
    showTypingIndicator();
    setSendDisabled(true);

    var messageBody = currentQuote
        ? '[인용: ' + currentQuote + ']\n' + text
        : text;

    var chatPayload = { user_query: messageBody, chat_session_id: currentSessionId };
    if (cardIdParam) chatPayload.card_id = cardIdParam;
    if (wasNewChat && recoCardIds.length) {
        chatPayload.reco_card_ids = recoCardIds;
        chatPayload.reco_message = recoMessage;
        if (selectedRecoCardId) chatPayload.selected_reco_card_id = selectedRecoCardId;
        recoCardIds = [];
        selectedRecoCardId = null;
    }

    fetch('/api/chatbot/chat/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
            'Authorization': 'Bearer ' + getAuthToken()
        },
        body: JSON.stringify(chatPayload),
    })
        .then(function (res) {
            if (!res.ok) throw new Error('server_error');
            return res.json();
        })
        .then(function (data) {
            hideTypingIndicator();
            setSendDisabled(false);
            currentSessionId = data.chat_session_id || currentSessionId;
            console.log("api chatbot chat :" + JSON.stringify(data))    //todo: delete

            var foulCount = data.foul_count;
            var isProfanity = data.error === 'profanity_detected'
                || (data.llm_detail && data.llm_detail.detail && data.llm_detail.detail.error === 'profanity_detected');

            if (isProfanity) {
                if (userMsgEl && userMsgEl.parentNode) userMsgEl.parentNode.removeChild(userMsgEl);
                showProfanityModal(foulCount);
            } else if (data.routing === 'recommend' && data.recommendations && data.recommendations.length) {
                appendBotMsg(data.message || '관련된 카드들을 추천해드릴게요!');
                fetchAndRenderChatRecoCards(data.recommendations);
            } else {
                var reply = data.answer || data.message || data.detail || JSON.stringify(data);
                appendBotMsg(reply);
            }
            if (wasNewChat) fetchHistoryList();
        })
        .catch(function () {
            hideTypingIndicator();
            setSendDisabled(false);
            appendBotErrorMsg(userMsgEl);
        });
}

// ---- char counter & inline error ----
var chatInput = document.getElementById('chatInput');
var charCounter = document.getElementById('charCounter');
var inputError = document.getElementById('inputError');
var ciRow = document.getElementById('ciRow');
var MAX_LEN = 500;

function autoResizeChatInput() {
    chatInput.style.height = 'auto';
    chatInput.style.height = chatInput.scrollHeight + 'px';
}

chatInput.addEventListener('input', function () {
    autoResizeChatInput();
    var len = chatInput.value.length;
    charCounter.textContent = len + ' / ' + MAX_LEN;
    var overLimit = len >= MAX_LEN;
    charCounter.style.color = overLimit ? 'var(--color-danger, #d94f4f)' : 'var(--text-placeholder)';
    if (!overLimit) {
        inputError.style.display = 'none';
        ciRow.style.borderColor = '';
    }
});

document.getElementById('sendBtn').addEventListener('click', sendMsg);
document.getElementById('chatInput').addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        sendMsg();
    }
});

