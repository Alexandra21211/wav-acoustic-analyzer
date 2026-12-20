import base64
import unittest
from pathlib import Path

from httpx import ASGITransport, AsyncClient

from web.app import app


class WebApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url='http://testserver')
        self.addAsyncCleanup(self.client.aclose)
        self.project_root = Path(__file__).resolve().parents[1]
        self.demo = (self.project_root / 'examples' / 'two_notes.wav').read_bytes()

    async def test_index_and_static_script(self):
        page = await self.client.get('/')
        self.assertEqual(page.status_code, 200)
        self.assertIn('text/html', page.headers['content-type'])
        self.assertIn('/static/app.js', page.text)

        script = await self.client.get('/static/app.js')
        self.assertEqual(script.status_code, 200)
        script_path = self.project_root / 'web' / 'static' / 'app.js'
        self.assertEqual(script.content, script_path.read_bytes())

    async def test_download_demo(self):
        response = await self.client.get('/demo.wav')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['content-type'], 'audio/wav')
        self.assertEqual(response.content, self.demo)

    async def test_spectrum_for_two_fragments(self):
        fragments = (({'start': 0, 'stop': 1}, [440, 880]), ({'start': 1}, [660]))
        for params, expected_peaks in fragments:
            with self.subTest(params=params):
                result = await self.analyze_demo(params)
                self.assertEqual(len(result['peaks']), len(expected_peaks))
                for actual, expected in zip(result['peaks'], expected_peaks):
                    self.assertAlmostEqual(actual, expected, delta=1)

    async def test_spectrogram(self):
        result = await self.analyze_demo({'mode': 'spectrogram'})
        self.assertEqual(result['peaks'], [])

    async def test_invalid_wav(self):
        response = await self.client.post('/analyze', content=b'invalid audio')
        self.assertEqual(response.status_code, 422)
        self.assertIn('WAV', response.json()['detail'])

    async def test_invalid_analysis_parameters(self):
        cases = (({'start': 1, 'stop': 0}, 'фрагмента'), ({'mode': 'unknown'}, 'режим'))
        for params, message in cases:
            with self.subTest(params=params):
                response = await self.client.post('/analyze', params=params, content=self.demo)
                self.assertEqual(response.status_code, 422)
                self.assertIn(message, response.json()['detail'])

    async def test_upload_size_limit(self):
        content = bytes(8 * 1024 * 1024 + 1)
        response = await self.client.post('/analyze', content=content)
        self.assertEqual(response.status_code, 413)
        self.assertIn('8 МиБ', response.json()['detail'])

    async def analyze_demo(self, params):
        response = await self.client.post('/analyze', params=params, content=self.demo)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result['rate'], 16000)
        self.assertEqual(result['duration'], 2)
        image = base64.b64decode(result['image'], validate=True)
        self.assertTrue(image.startswith(b'\x89PNG\r\n\x1a\n'))
        return result
