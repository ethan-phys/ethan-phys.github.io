var normal = document.getElementById("nav-menu");
var reverse = document.getElementById("nav-menu-left");

var icon = normal !== null ? normal : reverse;

// Toggle the "menu-open" % "menu-opn-left" classes
function toggle() {
	  var navRight = document.getElementById("nav");
	  var navLeft = document.getElementById("nav-left");
	  var nav = navRight !== null ? navRight : navLeft;

	  var button = document.getElementById("menu");
	  var site = document.getElementById("wrap");
	  
	  if (nav.className == "menu-open" || nav.className == "menu-open-left") {
	  	  nav.className = "";
	  	  button.className = "";
	  	  site.className = "";
	  } else if (reverse !== null) {
	  	  nav.className += "menu-open-left";
	  	  button.className += "btn-close";
	  	  site.className += "fixed";
	  } else {
	  	  nav.className += "menu-open";
	  	  button.className += "btn-close";
	  	  site.className += "fixed";
	    }
	}

// Ensures backward compatibility with IE old versions
function menuClick() {
	if (document.addEventListener && icon !== null) {
		icon.addEventListener('click', toggle);
	} else if (document.attachEvent && icon !== null) {
		icon.attachEvent('onclick', toggle);
	} else {
		return;
	}
}

menuClick();
// Home page photo slideshow. Progressively enhanced: without JS the first
// photo simply stays put, and prefers-reduced-motion keeps it static.
function photoSlideshow() {
	var show = document.querySelector("[data-slideshow]");
	if (!show) return;

	var slides = show.querySelectorAll(".photo-slide");
	if (slides.length < 2) return;

	var dots = document.querySelectorAll("[data-slide-dot]");
	var current = 0;
	var timer = null;
	var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

	function showSlide(next) {
		slides[current].classList.remove("is-active");
		slides[current].setAttribute("aria-hidden", "true");
		if (dots[current]) {
			dots[current].classList.remove("is-active");
			dots[current].removeAttribute("aria-current");
		}

		current = (next + slides.length) % slides.length;

		slides[current].classList.add("is-active");
		slides[current].setAttribute("aria-hidden", "false");
		if (dots[current]) {
			dots[current].classList.add("is-active");
			dots[current].setAttribute("aria-current", "true");
		}
	}

	function start() {
		if (reduced || timer) return;
		timer = setInterval(function () { showSlide(current + 1); }, 5000);
	}

	function stop() {
		clearInterval(timer);
		timer = null;
	}

	for (var i = 0; i < dots.length; i++) {
		dots[i].addEventListener("click", function (event) {
			for (var j = 0; j < dots.length; j++) {
				if (dots[j] === event.currentTarget) showSlide(j);
			}
			stop();
			start();
		});
	}

	show.addEventListener("mouseenter", stop);
	show.addEventListener("mouseleave", start);
	show.addEventListener("focusin", stop);
	show.addEventListener("focusout", start);

	start();
}

photoSlideshow();
