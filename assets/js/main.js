/*
	Massively by HTML5 UP
	html5up.net | @ajlkn
	Free for personal and commercial use under the CCA 3.0 license (html5up.net/license)

	Modified: Scroll-based intro fade (replaces binary scrollex toggle)
*/

(function ($) {
	var $window = $(window),
		$body = $('body'),
		$wrapper = $('#wrapper'),
		$header = $('#header'),
		$nav = $('#nav'),
		$main = $('#main'),
		$navPanelToggle,
		$navPanel,
		$navPanelInner;

	// **********************
	// Breakpoints
	// **********************

	breakpoints({
		default: ['1681px', null],
		xlarge: ['1281px', '1680px'],
		large: ['981px', '1280px'],
		medium: ['737px', '980px'],
		small: ['481px', '736px'],
		xsmall: ['361px', '480px'],
		xxsmall: [null, '360px'],
	});

	// **********************
	// Parallax
	// **********************

	$.fn._parallax = function (intensity) {
		var $window = $(window),
			$this = $(this);

		if (this.length == 0 || intensity === 0) return $this;

		if (this.length > 1) {
			for (var i = 0; i < this.length; i++) $(this[i])._parallax(intensity);

			return $this;
		}

		if (!intensity) intensity = 0.25;

		$this.each(function () {
			var $t = $(this),
				$bg = $('<div class="bg"></div>').appendTo($t),
				on,
				off;

			on = function () {
				$bg.removeClass('fixed').css('transform', 'matrix(1,0,0,1,0,0)');

				$window.on('scroll._parallax', function () {
					var pos = parseInt($window.scrollTop()) - parseInt($t.position().top);

					$bg.css('transform', 'matrix(1,0,0,1,0,' + pos * intensity + ')');
				});
			};

			off = function () {
				$bg.addClass('fixed').css('transform', 'none');

				$window.off('scroll._parallax');
			};

			if (
				browser.name == 'ie' ||
				browser.name == 'edge' ||
				window.devicePixelRatio > 1 ||
				browser.mobile
			)
				off();
			else {
				breakpoints.on('>large', on);
				breakpoints.on('<=large', off);
			}
		});

		$window
			.off('load._parallax resize._parallax')
			.on('load._parallax resize._parallax', function () {
				$window.trigger('scroll');
			});

		return $(this);
	};

	// **********************
	// Page load
	// **********************

	$window.on('load', function () {
		window.setTimeout(function () {
			$body.removeClass('is-preload');
		}, 100);
	});

	$('.scrolly').scrolly();

	$wrapper._parallax(0.925);

	// **********************
	// Phone menu
	// **********************

	$navPanelToggle = $('<a href="#navPanel" id="navPanelToggle">Menu</a>').appendTo($wrapper);

	$header.scrollex({
		bottom: '5vh',
		enter: function () {
			$navPanelToggle.removeClass('alt');
		},
		leave: function () {
			$navPanelToggle.addClass('alt');
		},
	});

	$navPanel = $(
		'<div id="navPanel">' +
			'<nav>' +
			'</nav>' +
			'<a href="#navPanel" class="close"></a>' +
			'</div>',
	)
		.appendTo($body)
		.panel({
			delay: 500,
			hideOnClick: true,
			hideOnSwipe: true,
			resetScroll: true,
			resetForms: true,
			side: 'right',
			target: $body,
			visibleClass: 'is-navPanel-visible',
		});

	$navPanel.on('click', '.subscribe-trigger, .share-trigger', function () {
		$navPanel._hide();
	});

	$navPanelInner = $navPanel.children('nav');

	var $navContent = $nav.children();

	breakpoints.on('>medium', function () {
		$navContent.appendTo($nav);

		$nav.find('.icons, .icon').removeClass('alt');
	});

	breakpoints.on('<=medium', function () {
		$navContent.appendTo($navPanelInner);

		$navPanelInner.find('.icons, .icon').addClass('alt');
	});

	if (browser.os == 'wp' && browser.osVersion < 10) $navPanel.css('transition', 'none');

	// **********************
	// Intro fade
	// **********************

	var INTRO_FADE_PORTION = 0.3;
	var $intro = $('#intro');

	if ($intro.length > 0) {
		if (browser.name == 'ie') {
			$window
				.on('resize.ie-intro-fix', function () {
					var h = $intro.height();

					if (h > $window.height()) $intro.css('height', 'auto');
					else $intro.css('height', h);
				})
				.trigger('resize.ie-intro-fix');
		}

		var introHeight = $intro.outerHeight();

		function updateScrollFade() {
			var scrollTop = $window.scrollTop();
			var fadeEnd = introHeight * INTRO_FADE_PORTION;
			var progress = Math.min(scrollTop / fadeEnd, 1);

			$intro.css('opacity', 1 - progress);
			$nav.css('opacity', progress);
			$main.css('opacity', progress);

			if (progress >= 1) {
				$intro.addClass('hidden');
			} else {
				$intro.removeClass('hidden');
			}
		}

		$intro.css({ transition: 'none', transform: 'none' });
		$nav.css({ opacity: 0, transition: 'none', transform: 'none' });
		$main.css('opacity', 0);
		$window.on('scroll.intro-fade', updateScrollFade);
		$window.on('resize.intro-fade', function () {
			introHeight = $intro.outerHeight();
			updateScrollFade();
		});
		updateScrollFade();
	}
})(jQuery);
