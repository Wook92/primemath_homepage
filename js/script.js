document.addEventListener('DOMContentLoaded', function(){
    var v = new Date().getTime();
    // Published pages already contain these components in their initial HTML.
    // Keep the loader only for a newly created page before its first SEO build.
    if (!$('.head > header').length) {
        $('.head').load('/head.html?v=' + v);
    }
    if (!$('.footer').children().length) {
        $('.footer').load('/footer.html?v=' + v);
    }
});


