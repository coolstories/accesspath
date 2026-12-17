$(function() {
	$('a[href*="#"]:not([href="#"])').on('click',function() {
        $url = $(this).attr('href').replace(window.location.pathname,"");
        // target = $(this).attr('href').split("#").slice(-1)[0];
        $url = $url.split("#").slice(-1)[0];
        target = $('[name=' + $url +']');
        
		target = target.length > 0 ? target : $('[id=' + $url +']');
		//console.log("hash click9");
		if (target.length) {
			$('html, body').animate({
				scrollTop: target.offset().top - 200
			}, 1000);
			target.attr("tabindex","0");
            target.trigger("focus");

			return false;
		}
	});

});