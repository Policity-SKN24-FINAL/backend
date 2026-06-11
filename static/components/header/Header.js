export default class Header {
  constructor(options = {}) {
    this.activeNav  = options.activeNav  || '';
    this.isLoggedIn = options.isLoggedIn || false;
    this.userName   = options.userName   || '';
    this._el        = null;
  }

  static get NAV_ITEMS() {
    const U = window.URLS || {};
    return [
      { id: 'bus-stop',    label: '도시 투어',  icon: '🏙️',  href: U.busStop       || '/bus/stop/'       },
      { id: 'policy-card', label: '정책 카드',  icon: '📋',  href: U.policyCard    || '/cards/policy/'   },
      { id: 'news-card',   label: '뉴스 카드',  icon: '📰',  href: U.newsCard      || '/cards/news/'     },
      { id: 'debate',      label: '토론 광장',  icon: '💬',  href: '#'                                   },
      { id: 'mypage',      label: '마이페이지', icon: '👤',  href: U.mypageProfile || '/mypage/profile/' },
      { id: 'history',     label: '히스토리',   icon: '📜',  href: U.history       || '/history/'        },
    ];
  }

  _buildNav() {
    return Header.NAV_ITEMS.map(item => `
      <a href="${item.href}"
         class="nav-link ${this.activeNav === item.id ? 'active' : ''}"
         data-nav="${item.id}">
        <span class="nav-icon">${item.icon}</span>
        ${item.label}
      </a>`).join('');
  }

  _buildActions() {
    const U = window.URLS || {};
    if (this.isLoggedIn) {
      const initials = this.userName ? this.userName.slice(0, 1) : 'U';
      return `
        <div class="header-user" id="headerUserMenu">
          <div class="header-avatar">${initials}</div>
          <span style="font-size:var(--font-size-md);font-weight:var(--font-weight-medium);">${this.userName}</span>
        </div>`;
    }
    return `
      <a href="${U.login  || '/login/'}"  class="header-btn-login">로그인</a>
      <a href="${U.signup || '/signup/'}" class="header-btn-signup">회원가입</a>`;
  }

  _template() {
    const U = window.URLS || {};
    return `
      <header class="site-header" role="banner">
        <div class="header-inner">
          <a href="${U.landing || '/'}" class="header-logo" aria-label="PoliCity 홈">
            <div class="header-logo-icon">P<span class="header-logo-flag"></span></div>
            <span class="header-logo-text">Poli<span>City</span></span>
          </a>
          <nav class="header-nav" role="navigation" aria-label="주요 메뉴">
            ${this._buildNav()}
          </nav>
          <div class="header-actions">
            ${this._buildActions()}
          </div>
          <button class="header-hamburger" aria-label="메뉴 열기" aria-expanded="false" id="headerHamburger">
            <span></span><span></span><span></span>
          </button>
        </div>
      </header>`;
  }

  mount(container, position = 'prepend') {
    const wrapper = document.createElement('div');
    wrapper.innerHTML = this._template();
    this._el = wrapper.firstElementChild;
    if (position === 'prepend') container.prepend(this._el);
    else container.append(this._el);
    this._bindEvents();
    return this;
  }

  _bindEvents() {
    const hamburger = this._el.querySelector('#headerHamburger');
    const nav       = this._el.querySelector('.header-nav');
    if (!hamburger) return;
    hamburger.addEventListener('click', () => {
      const isOpen = nav.classList.toggle('open');
      hamburger.setAttribute('aria-expanded', String(isOpen));
      nav.style.display = isOpen ? 'flex' : '';
    });
  }

  setLoggedIn(state, userName = '') {
    this.isLoggedIn = state;
    this.userName   = userName;
    const actions = this._el.querySelector('.header-actions');
    if (actions) actions.innerHTML = this._buildActions();
  }

  setActiveNav(navId) {
    this.activeNav = navId;
    this._el.querySelectorAll('.nav-link').forEach(link => {
      link.classList.toggle('active', link.dataset.nav === navId);
    });
  }
}
