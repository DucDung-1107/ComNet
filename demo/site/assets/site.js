const images = [...document.images];
const status = document.querySelector('output');
function updateImageCount() {
  const ready = images.filter(image => image.complete && image.naturalWidth > 0).length;
  status.value = `${ready}/${images.length} ảnh đã tải`;
}
for (const image of images) {
  image.addEventListener('load', updateImageCount);
  image.addEventListener('error', updateImageCount);
}
updateImageCount();
