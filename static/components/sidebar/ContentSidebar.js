/**
 * Content Sidebar (Category Navigation for News/Policy pages)
 * Usage:
 *   import ContentSidebar from '../../components/sidebar/ContentSidebar.js';
 *   new ContentSidebar({ active: 'housing', type: 'policy' }).mount(container);
 */
export default class ContentSidebar {
  constructor(options = {}) {
    this.active  = options.active  || '';
    this.type    = options.type    || 'policy'; // 'policy' | 'news'
    this.onSelect = options.onSelect || null;
  }

  static CATEGORIES = [
    { id: 'all',     label: '전체',    icon: '🏠', dotClass: '' },
    { id: 'work',    label: '일자리',  icon: '💼', dotClass: 'work' },
    { id: 'housing', label: '주거',    icon: '🏘️', dotClass: 'housing' },
    { id: 'edu',     label: '교육',    icon: '📚', dotClass: 'edu' },
    { id: 'culture', label: '문화',    icon: '🎨', dotClass: 'culture' },
    { id: 'welfare', label: '생활복지', icon: '❤️', dotClass: 'welfare' },
    { id: 'finance', label: '금융',    icon: '💰', dotClass: 'finance' },
  ];

  _template() {
    const title = this.type === 'news' ? '📰 뉴스 카테고리' : '📋 정책 카테고리';
    const items = ContentSidebar.CATEGORIES.map(cat => `
      <button class="sidebar-category-item ${this.active === cat.id ? 'active' : ''}"
              data-category="${cat.id}">
        <span class="sidebar-category-icon">${cat.icon}</span>
        ${cat.label}
      </button>
    `).join('');

    return `
      <aside class="sidebar">
        <div class="content-sidebar">
          <div class="content-sidebar-header">${title}</div>
          <div class="sidebar-category-list">${items}</div>
          <div class="sidebar-mascot-area">
            <img src="../../assets/images/mascot-poli.png"
                 alt="폴리"
                 class="sidebar-mascot-img"
                 onerror="this.style.display='none'">
            <p class="sidebar-mascot-speech">
              관심 있는 카테고리를 선택해 보세요!
            </p>
          </div>
        </div>
      </aside>
    `;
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
    this._el.querySelectorAll('.sidebar-category-item').forEach(btn => {
      btn.addEventListener('click', () => {
        this._el.querySelectorAll('.sidebar-category-item')
          .forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        this.active = btn.dataset.category;
        if (this.onSelect) this.onSelect(this.active);
      });
    });
  }
}
