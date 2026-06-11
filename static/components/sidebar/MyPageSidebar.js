export default class MyPageSidebar {
  constructor(options = {}) {
    this.active = options.active || 'profile';
    this.user   = options.user   || { name: '정탐험가', email: 'policy.explorer@policity.kr' };
  }

  static get NAV_ITEMS() {
    const U = window.URLS || {};
    return [
      { id: 'profile',  label: '회원정보 관리', icon: '👤', href: U.mypageProfile  || '/mypage/profile/'  },
      { id: 'withdraw', label: '회원 탈퇴',     icon: '🚪', href: U.mypageWithdraw || '/mypage/withdraw/' },
      { id: 'bookmark', label: '북마크',        icon: '🔖', href: U.mypageBookmark || '/mypage/bookmark/' },
      { id: 'history',  label: '히스토리',      icon: '📜', href: U.history        || '/history/'         },
    ];
  }

  _template() {
    const initials = this.user.name ? this.user.name.slice(0, 1) : 'U';
    const navItems = MyPageSidebar.NAV_ITEMS.map(item => `
      <a href="${item.href}"
         class="mypage-nav-item ${this.active === item.id ? 'active' : ''}"
         data-nav="${item.id}">
        <span class="nav-item-icon">${item.icon}</span>
        ${item.label}
      </a>`).join('');

    return `
      <aside class="sidebar">
        <div class="mypage-sidebar">
          <div class="mypage-sidebar-header">
            <div class="mypage-sidebar-avatar">${initials}</div>
            <div>
              <div class="mypage-sidebar-name">${this.user.name}</div>
              <div class="mypage-sidebar-email">${this.user.email}</div>
            </div>
          </div>
          <nav aria-label="마이페이지 메뉴">
            ${navItems}
          </nav>
        </div>
      </aside>`;
  }

  mount(container, position = 'append') {
    const wrapper = document.createElement('div');
    wrapper.innerHTML = this._template();
    this._el = wrapper.firstElementChild;
    if (position === 'prepend') container.prepend(this._el);
    else container.append(this._el);
    return this;
  }
}
