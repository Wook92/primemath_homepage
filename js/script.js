document.addEventListener('DOMContentLoaded', function(){
    var v = new Date().getTime();
    $('.head').load('/head.html?v=' + v);
    $('.footer').load('/footer.html?v=' + v);
});


