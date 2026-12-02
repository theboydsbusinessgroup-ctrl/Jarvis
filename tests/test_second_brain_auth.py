import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException, Request

from api.index import SecondBrainRequest, etsy_callback, second_brain, build_state
from src.integrations.second_brain import SecondBrainResult
from src.integrations.second_brain import call_second_brain


def request(headers=()):
    return Request({'type': 'http', 'method': 'POST', 'scheme': 'https', 'path': '/api/second-brain',
                    'headers': [(key.encode(), value.encode()) for key, value in headers],
                    'server': ('jarvis.test', 443), 'query_string': b''})


class SecondBrainSecurityTests(unittest.TestCase):
    def test_anonymous_request_cannot_read_state_or_spend(self):
        with patch('api.index.call_second_brain') as worker:
            with self.assertRaises(HTTPException) as error:
                second_brain(SecondBrainRequest(task='Review my projects'), request())
        self.assertEqual(error.exception.status_code, 401)
        worker.assert_not_called()

    def test_authenticated_owner_can_request_review(self):
        result = SecondBrainResult(status='ok', model='test', review_mode='parallel', response='review')
        with patch.dict(os.environ, {'JARVIS_OWNER_KEY': 'test-owner'}), patch('api.index.call_second_brain', return_value=result):
            response = second_brain(SecondBrainRequest(task='Review my projects'), request([('authorization', 'Bearer test-owner')]))
        self.assertEqual(response['response'], 'review')

    def test_etsy_error_is_plain_text_not_executable_html(self):
        response = etsy_callback(error='<script>alert(1)</script>')
        self.assertNotIn('<script>', response)
        self.assertIn('&lt;script&gt;', response)

    def test_unconnected_ledger_does_not_claim_observed_zero(self):
        result = build_state()['verified_revenue']
        self.assertEqual(result['status'], 'not_connected')
        self.assertIsNone(result['observed_at'])

    def test_reasoning_only_response_is_not_returned_as_final_answer(self):
        with patch.dict(os.environ, {'JARVIS_LLM_BASE_URL': 'http://x/v1', 'JARVIS_LLM_API_KEY': 'test-key'}), \
             patch('src.integrations.second_brain.build_context_packet', return_value='test packet'), \
             patch('src.integrations.second_brain._request_json', return_value={
                 'choices': [{'message': {'content': '', 'reasoning': 'private internal reasoning'}}],
             }):
            result = call_second_brain(task='Review the portfolio')
        self.assertEqual(result.status, 'error')
        self.assertIsNone(result.response)
        self.assertNotIn('private internal reasoning', result.error)


OK_BODY = {'choices': [{'message': {'content': 'APPROVE'}}]}
ANTHROPIC_BODY = {'model': 'claude-sonnet-5-5', 'content': [{'type': 'thinking', 'thinking': 'x'}, {'type': 'text', 'text': 'APPROVE'}],
                  'usage': {'input_tokens': 1, 'output_tokens': 1}}
KEYS = ('JARVIS_LLM_API_KEY', 'OPENROUTER_API_KEY', 'JARVIS_LLM_BASE_URL', 'ANTHROPIC_API_KEY',
        'JARVIS_SECOND_BRAIN_MODEL', 'JARVIS_ANTHROPIC_MODEL', 'JARVIS_LLM_TIMEOUT')


def _call(env, body=OK_BODY):
    with patch.dict(os.environ, env, clear=True), \
         patch('src.integrations.second_brain.build_context_packet', return_value='p'), \
         patch('src.integrations.second_brain._request_json', return_value=body) as req:
        result = call_second_brain(task='t')
    return result, req


class SecondBrainEndpointTests(unittest.TestCase):
    def test_branch1_base_url_uses_openai_compatible_path(self):
        result, req = _call({'JARVIS_LLM_BASE_URL': 'http://localhost:11434/v1/', 'ANTHROPIC_API_KEY': 'a', 'OPENROUTER_API_KEY': 'o'})
        self.assertEqual(result.status, 'ok')
        self.assertEqual(req.call_args.args[0], 'http://localhost:11434/v1/chat/completions')
        self.assertEqual(req.call_args.kwargs['body']['model'], 'qwen2.5:7b')
        headers = req.call_args.kwargs['headers']
        self.assertNotIn('Authorization', headers)
        self.assertNotIn('x-api-key', headers)

    def test_branch2_anthropic_request_shape_and_headers(self):
        result, req = _call({'ANTHROPIC_API_KEY': 'ak', 'OPENROUTER_API_KEY': 'ok'}, ANTHROPIC_BODY)
        self.assertEqual(result.status, 'ok')
        self.assertEqual(result.response, 'APPROVE')
        self.assertEqual(result.model, 'claude-sonnet-5-5')
        self.assertEqual(result.usage, ANTHROPIC_BODY['usage'])
        self.assertEqual(req.call_args.args[0], 'https://api.anthropic.com/v1/messages')
        self.assertEqual(req.call_args.kwargs['method'], 'POST')
        self.assertEqual(req.call_args.kwargs['headers'], {
            'x-api-key': 'ak', 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
        body = req.call_args.kwargs['body']
        self.assertEqual(body['model'], 'claude-sonnet-5-5')
        self.assertIn('system', body)
        self.assertEqual(body['messages'], [{'role': 'user', 'content': 'p'}])
        self.assertIn('max_tokens', body)
        self.assertEqual(req.call_args.kwargs['timeout'], 120)

    def test_anthropic_model_and_timeout_overrides(self):
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'JARVIS_SECOND_BRAIN_MODEL': 'claude-x', 'JARVIS_LLM_TIMEOUT': '300'}, ANTHROPIC_BODY)
        self.assertEqual(req.call_args.kwargs['body']['model'], 'claude-x')
        self.assertEqual(req.call_args.kwargs['timeout'], 300)

    def test_anthropic_ignores_openrouter_style_model_id(self):
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'JARVIS_SECOND_BRAIN_MODEL': 'anthropic/claude-sonnet-5'}, ANTHROPIC_BODY)
        self.assertEqual(req.call_args.kwargs['body']['model'], 'claude-sonnet-5-5')

    def test_jarvis_anthropic_model_takes_precedence(self):
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'JARVIS_SECOND_BRAIN_MODEL': 'claude-x', 'JARVIS_ANTHROPIC_MODEL': 'claude-y'}, ANTHROPIC_BODY)
        self.assertEqual(req.call_args.kwargs['body']['model'], 'claude-y')

    def test_openrouter_path_keeps_slash_model_override(self):
        _, req = _call({'OPENROUTER_API_KEY': 'ok', 'JARVIS_SECOND_BRAIN_MODEL': 'anthropic/claude-x'})
        self.assertEqual(req.call_args.kwargs['body']['model'], 'anthropic/claude-x')

    def test_anthropic_max_tokens_is_ok_but_flagged_truncated(self):
        result, _ = _call({'ANTHROPIC_API_KEY': 'ak'}, dict(ANTHROPIC_BODY, stop_reason='max_tokens'))
        self.assertEqual(result.status, 'ok')
        self.assertTrue(result.truncated)
        self.assertIn('truncated', result.note)
        self.assertTrue(result.to_dict()['truncated'])

    def test_anthropic_end_turn_not_truncated(self):
        result, _ = _call({'ANTHROPIC_API_KEY': 'ak'}, dict(ANTHROPIC_BODY, stop_reason='end_turn'))
        self.assertFalse(result.truncated)
        self.assertIsNone(result.note)

    def test_anthropic_response_without_text_is_error(self):
        result, _ = _call({'ANTHROPIC_API_KEY': 'ak'}, {'content': [{'type': 'thinking', 'thinking': 'secret'}]})
        self.assertEqual(result.status, 'error')
        self.assertIsNone(result.response)
        self.assertNotIn('secret', result.error)

    def test_anthropic_http_error_is_error_result(self):
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'ak'}, clear=True), \
             patch('src.integrations.second_brain.build_context_packet', return_value='p'), \
             patch('src.integrations.second_brain._request_json', side_effect=RuntimeError('HTTP 401: bad')):
            result = call_second_brain(task='t')
        self.assertEqual(result.status, 'error')
        self.assertIn('HTTP 401', result.error)

    def test_branch3_openrouter_defaults(self):
        result, req = _call({'OPENROUTER_API_KEY': 'ok'})
        self.assertEqual(result.status, 'ok')
        self.assertEqual(req.call_args.args[0], 'https://openrouter.ai/api/v1/chat/completions')
        self.assertEqual(req.call_args.kwargs['headers']['Authorization'], 'Bearer ok')
        self.assertEqual(req.call_args.kwargs['body']['model'], 'anthropic/claude-sonnet-5')

    def test_branch4_nothing_configured(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch('src.integrations.second_brain.build_context_packet', return_value='p'), \
             patch('src.integrations.second_brain._request_json') as req:
            result = call_second_brain(task='t')
        self.assertEqual(result.status, 'not_configured')
        self.assertEqual(result.error, 'No LLM configured: set ANTHROPIC_API_KEY')
        req.assert_not_called()

    def test_anthropic_key_never_sent_to_other_hosts(self):
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'JARVIS_LLM_BASE_URL': 'https://example.com/v1', 'JARVIS_LLM_API_KEY': 'p'})
        self.assertNotIn('ak', str(req.call_args))
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'OPENROUTER_API_KEY': 'ok'}, ANTHROPIC_BODY)
        self.assertNotIn('ok', str(req.call_args.kwargs['headers'].values()))
        _, req = _call({'ANTHROPIC_API_KEY': 'ak', 'JARVIS_LLM_BASE_URL': 'https://openrouter.ai/api/v1', 'OPENROUTER_API_KEY': 'ok'})
        self.assertNotIn('ak', str(req.call_args))

    def test_key_sends_authorization_header(self):
        _, req = _call({'OPENROUTER_API_KEY': 'fallback', 'JARVIS_LLM_BASE_URL': 'https://openrouter.ai/api/v1'})
        self.assertEqual(req.call_args.kwargs['headers']['Authorization'], 'Bearer fallback')
        _, req = _call({'OPENROUTER_API_KEY': 'fallback', 'JARVIS_LLM_API_KEY': 'primary', 'JARVIS_LLM_BASE_URL': 'https://openrouter.ai/api/v1'})
        self.assertEqual(req.call_args.kwargs['headers']['Authorization'], 'Bearer primary')

    def test_connection_error_with_explicit_url_is_error(self):
        with patch.dict(os.environ, {'JARVIS_LLM_BASE_URL': 'http://ollama.internal:11434/v1'}, clear=True), \
             patch('src.integrations.second_brain.build_context_packet', return_value='p'), \
             patch('src.integrations.second_brain._request_json', side_effect=RuntimeError('Network error: refused')):
            result = call_second_brain(task='t')
        self.assertEqual(result.status, 'error')
        self.assertIn('refused', result.error)

    def test_openrouter_key_fallback_only_for_openrouter_host(self):
        _, req = _call({'OPENROUTER_API_KEY': 'fallback', 'JARVIS_LLM_BASE_URL': 'https://example.com/v1'})
        self.assertNotIn('Authorization', req.call_args.kwargs['headers'])
        _, req = _call({'JARVIS_LLM_API_KEY': 'primary', 'JARVIS_LLM_BASE_URL': 'https://example.com/v1'})
        self.assertEqual(req.call_args.kwargs['headers']['Authorization'], 'Bearer primary')

    def test_timeout_configurable_default_120(self):
        _, req = _call({'JARVIS_LLM_BASE_URL': 'http://x/v1'})
        self.assertEqual(req.call_args.kwargs['timeout'], 120)
        _, req = _call({'JARVIS_LLM_BASE_URL': 'http://x/v1', 'JARVIS_LLM_TIMEOUT': '300'})
        self.assertEqual(req.call_args.kwargs['timeout'], 300)
