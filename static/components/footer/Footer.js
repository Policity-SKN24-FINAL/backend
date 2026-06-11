export default class Footer {
  static get LINKS() {
    const U = window.URLS || {};
    return [
      { label: '서비스 소개',      href: '#'                      },
      { label: '이용약관',         href: U.terms || '/terms/'     },
      { label: '개인정보처리방침', href: '#'                      },
    ];
  }

  _template() {
    const links = Footer.LINKS.map((l, i) => `
      ${i > 0 ? '<span class="footer-sep" aria-hidden="true">|</span>' : ''}
      <a href="${l.href}" class="footer-link">${l.label}</a>`).join('');

    return `
      <footer class="site-footer" role="contentinfo">
        <div class="footer-inner">
          <nav class="footer-links" aria-label="푸터 메뉴">
            ${links}
          </nav>
          <p class="footer-copy">© 2025 PoliCity. All rights reserved.</p>
        </div>
      </footer>`;
  }

  mount(container) {
    const wrapper = document.createElement('div');
    wrapper.innerHTML = this._template();
    this._el = wrapper.firstElementChild;
    container.append(this._el);
    return this;
  }
}
