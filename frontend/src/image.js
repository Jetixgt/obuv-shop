const MAX_WIDTH = 300
const MAX_HEIGHT = 200

// Уменьшает фото до 300×200 пикселей, пропорции сохраняются
export async function shrinkImage(file) {
  const image = await createImageBitmap(file)
  const scale = Math.min(1, MAX_WIDTH / image.width, MAX_HEIGHT / image.height)
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(image.width * scale))
  canvas.height = Math.max(1, Math.round(image.height * scale))
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height)
  const type = file.type === 'image/png' ? 'image/png' : 'image/jpeg'
  return new Promise((resolve) => canvas.toBlob(resolve, type, 0.9))
}

export const photoUrl = (name) => (name ? `/api/images/${name}` : '/no-photo.svg')
