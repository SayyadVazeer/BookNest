// Small progressive enhancements: mobile nav, dismissible toasts.
(function () {
    var navToggle = document.getElementById('navToggle');
    var siteNav = document.getElementById('siteNav');

    if (navToggle && siteNav) {
        navToggle.addEventListener('click', function () {
            var open = siteNav.classList.toggle('is-open');
            navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        });
    }

    function dismiss(toast) {
        toast.classList.add('is-leaving');
        window.setTimeout(function () { toast.remove(); }, 260);
    }

    document.querySelectorAll('.toast').forEach(function (toast) {
        var close = toast.querySelector('.toast-close');
        if (close) {
            close.addEventListener('click', function () { dismiss(toast); });
        }
        window.setTimeout(function () { dismiss(toast); }, 6000);
    });
})();
