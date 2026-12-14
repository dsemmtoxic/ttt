"""Diagnóstico de metadados de posts públicos; não baixa nem exibe mídia."""
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlparse

LINKS = [
    'https://x.com/neymarjr/status/2130654738249298052/video/1',
    'https://x.com/neymarjr/status/1981043348228976946/video/1',
    'https://x.com/brenogd2_/status/2132246930302570571',
    'https://x.com/samengo_ofc/status/2131842501514576022',
    'https://x.com/i/status/2129657262893400309',
]


def post_id(url):
    parsed = urlparse(url)
    if parsed.hostname not in ('x.com', 'twitter.com', 'www.x.com', 'www.twitter.com'):
        raise ValueError('Domínio inválido')
    match = re.search(r'/status/(\d+)(?:/|$)', parsed.path)
    if not match:
        raise ValueError('ID não localizado')
    return match.group(1)


def metadata(tweet):
    result = {'id': str(tweet.id), 'data_post': getattr(tweet, 'created_at', None)}
    # Somente contagens; não exportar URLs ou conteúdo de mídias.
    media = []
    for item in getattr(tweet, 'media', None) or []:
        variants = getattr(item, 'streams', None) or []
        media.append({'tipo': getattr(item, 'type', None),
                      'variantes': len(variants),
                      'mp4': sum(getattr(v, 'content_type', None) == 'video/mp4' for v in variants)})
    result['midias'] = media
    result['quantidade_midias'] = len(media)
    return result


def error_info(exc):
    # Não persistir respostas brutas, cookies ou tokens.
    status = re.search(r'\bstatus:\s*(\d{3})', str(exc))
    return {'erro': type(exc).__name__, 'http': int(status.group(1)) if status else None}


async def timed(awaitable):
    return await asyncio.wait_for(awaitable, timeout=30)


def log(row):
    print(json.dumps(row, ensure_ascii=False), flush=True)


async def run(report):
    from twikit.guest import GuestClient
    report['versao'] = version('twifork')
    client = GuestClient(language='pt-BR', timeout=20)
    try:
        start = time.monotonic()
        try:
            await timed(client.activate())
            report['ativacao'] = {'status': 'OK', 'segundos': round(time.monotonic()-start, 3)}
        except Exception as exc:
            report['ativacao'] = {'status': 'FALHA', **error_info(exc)}
            log(report['ativacao'])
            for url in LINKS:
                report['posts'].append({'url': url, 'id': post_id(url), 'status': 'NAO_TESTADO'})
            report['feed'] = {'status': 'NAO_TESTADO'}
            return
        log(report['ativacao'])
        for index, url in enumerate(LINKS):
            start = time.monotonic()
            row = {'url': url, 'id': post_id(url)}
            try:
                tweet = await timed(client.get_tweet_by_id(row['id']))
                row['retorno'] = metadata(tweet)
                row['status'] = 'OK' if row['id'] == row['retorno']['id'] else 'ID_DIVERGENTE'
            except Exception as exc:
                row.update(status='FALHA', **error_info(exc))
            row['segundos'] = round(time.monotonic()-start, 3)
            report['posts'].append(row)
            log(row)
            if row.get('http') in (401, 403, 429) or row.get('erro') in ('Unauthorized', 'Forbidden', 'TooManyRequests'):
                for skipped in LINKS[index+1:]:
                    report['posts'].append({'url': skipped, 'id': post_id(skipped), 'status': 'NAO_TESTADO'})
                report['feed'] = {'status': 'NAO_TESTADO', 'motivo': 'restricao de acesso ou limite'}
                return
            await asyncio.sleep(1)
        start = time.monotonic()
        feed = {'perfil': 'neymarjr', 'solicitados': 40, 'modo': 'Tweets (feed geral)'}
        try:
            user = await timed(client.get_user_by_screen_name('neymarjr'))
            tweets = await timed(client.get_user_tweets(user.id, 'Tweets', count=40))
            posts = [metadata(t) for t in tweets]
            ids = {p['id'] for p in posts}
            feed.update(status='OK' if posts else 'VAZIO', retornados=len(posts),
                        com_video=sum(any(m['tipo'] in ('video', 'animated_gif') for m in p['midias']) for p in posts),
                        links_neymar_no_feed={post_id(u): post_id(u) in ids for u in LINKS[:2]}, posts=posts)
        except Exception as exc:
            feed.update(status='FALHA', **error_info(exc))
        feed['segundos'] = round(time.monotonic()-start, 3)
        report['feed'] = feed
        log({k: v for k, v in feed.items() if k != 'posts'})
    finally:
        await client.http.aclose()


def main():
    report = {'data_utc': datetime.now(timezone.utc).isoformat(), 'modo': 'visitante', 'posts': []}
    try:
        asyncio.run(run(report))
    except Exception as exc:
        report['erro_geral'] = error_info(exc)
        log(report['erro_geral'])
    finally:
        report['resumo'] = {s: sum(p['status'] == s for p in report['posts']) for s in ('OK', 'FALHA', 'ID_DIVERGENTE', 'NAO_TESTADO')}
        output = Path('relatorio.json')
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        log(report['resumo'])
        print(f'Relatório: {output.resolve()}')
    return 1 if 'erro_geral' in report else 0


if __name__ == '__main__':
    raise SystemExit(main())
