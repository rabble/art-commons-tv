(function () {
  'use strict';
  var controls = document.getElementById('artwork-controls');
  var image = document.getElementById('featured-art');
  var scene = document.getElementById('gallery-preview');
  var status = document.getElementById('preview-status');
  if (!controls || !image || !scene || !status) return;
  var artworks = {
    monet: { id: 'cma-136510', title: 'Water Lilies (Agapanthus)', artist: 'Claude Monet', source: 'Cleveland Museum of Art · CC0', alt: 'Claude Monet’s Water Lilies: a wide, luminous painting of blue water and floating flowers', color: '#e1ddcc' },
    hokusai: { id: 'aic-77333', title: 'Under the Wave off Kanagawa', artist: 'Katsushika Hokusai', source: 'Art Institute of Chicago · CC0', alt: 'Hokusai’s great blue wave curling above boats with Mount Fuji in the distance', color: '#d6dfe0' },
    night: { id: 'nps-0aee43fa-521d-4a17-ba59-c857d3b7b83a', title: 'Night sky over Eagle Lake', artist: 'NPS / Kelsey Graczyk', source: 'Acadia National Park · Public domain', alt: 'A luminous Milky Way stretching across a starry night sky above Eagle Lake in Acadia National Park', color: '#d4d5cb' }
  };
  var sequence = 0;
  controls.hidden = false;
  controls.addEventListener('click', function (event) {
    var button = event.target.closest('button[data-artwork]');
    if (!button || !controls.contains(button)) return;
    var art = artworks[button.getAttribute('data-artwork')];
    if (!art) return;
    var request = ++sequence;
    var next = new Image();
    scene.setAttribute('aria-busy', 'true');
    status.textContent = '';
    next.onload = function () {
      if (request !== sequence) return;
      image.src = next.src;
      image.alt = art.alt;
      document.getElementById('featured-title').textContent = art.title;
      document.getElementById('featured-artist').textContent = art.artist;
      document.getElementById('featured-source').textContent = art.source;
      scene.style.backgroundColor = art.color;
      Array.prototype.forEach.call(controls.querySelectorAll('button'), function (item) {
        item.setAttribute('aria-pressed', String(item === button));
      });
      scene.setAttribute('aria-busy', 'false');
    };
    next.onerror = function () {
      if (request !== sequence) return;
      scene.setAttribute('aria-busy', 'false');
      status.textContent = 'This preview couldn’t load. Try another view, or open the gallery.';
    };
    next.src = 'https://media.artcommonstv.rabblelabs.com/art/' + art.id + '/display.webp';
  });
}());
