from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import xml.etree.ElementTree as ET

ITUNES_NS = 'http://www.itunes.com/dtds/podcast-1.0.dtd'
ET.register_namespace('itunes', ITUNES_NS)


def itunes(tag):
    return f'{{{ITUNES_NS}}}{tag}'


def _cdata_sub(parent, tag, content, cdata_map, **attrib):
    '''Create a subelement whose text will be wrapped in CDATA on serialization.'''
    elem = ET.SubElement(parent, tag, **attrib)
    token = f'CDATATOKEN{id(elem)}'
    elem.text = token
    cdata_map[token] = content
    return elem


def save_rss_feed(audiobooks, save_path):
    '''Generates an rss feed for the audiobooks to be used with podcast apps'''
    save_path = Path(save_path)
    save_path.parent.mkdir(exist_ok=True)

    homepage_url = 'https://abpaudel.com/nepali-audiobooks/'
    github_url = 'https://github.com/abpaudel/nepali-audiobooks'
    cover_image = 'https://abpaudel.com/nepali-audiobooks/nepali-audiobooks.jpg'
    summary = ('A curated collection of Nepali audiobooks, novels and stories from Shruti Sambeg and other programs. '
               'The audiobooks are collected from publicly available sources.\n'
               f'Find more details at <a href="{homepage_url}">{homepage_url}</a>')

    cdata_map = {}

    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')

    ET.SubElement(channel, 'title').text = 'Nepali Audiobooks'
    ET.SubElement(channel, 'lastBuildDate').text = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
    ET.SubElement(channel, 'link').text = homepage_url
    ET.SubElement(channel, 'language').text = 'en-us'
    ET.SubElement(channel, itunes('author')).text = 'github.com/abpaudel'

    image_elem = ET.SubElement(channel, 'image')
    ET.SubElement(image_elem, 'url').text = cover_image
    ET.SubElement(image_elem, 'title').text = 'Nepali Audiobooks'
    ET.SubElement(image_elem, 'link').text = homepage_url

    _cdata_sub(channel, itunes('summary'), summary, cdata_map)
    _cdata_sub(channel, 'description', summary, cdata_map)

    ET.SubElement(channel, itunes('image'), href=cover_image)
    arts_cat = ET.SubElement(channel, itunes('category'), text='Arts')
    ET.SubElement(arts_cat, itunes('category'), text='Books')
    ET.SubElement(channel, itunes('explicit')).text = 'no'
    ET.SubElement(channel, itunes('keywords')).text = 'shruti sambeg, nepali novels, nepali audiobooks, nepali books'
    ET.SubElement(channel, itunes('type')).text = 'episodic'

    audiobook_count = 0
    total_episode_count = 0
    print('\nExporting audiobooks to RSS feed...')

    for audiobook in audiobooks:
        print(f"\t{audiobook['title']} ({len(audiobook['episodes'])} episodes)")
        base_dt = datetime.strptime(audiobook['timestamp'], '%a, %d %b %Y %H:%M:%S %z')
        for episode in audiobook['episodes']:
            ep_num = episode['episode_number']
            title = f"{audiobook['title']} - Episode {ep_num}"
            subtitle = episode['episode_name'] if episode['episode_name'] != '' else title
            description = f'{title}\n'
            description += f'Report issues with episodes at <a href="{github_url}/issues">{github_url}/issues</a>.\n\n'
            description += audiobook['description']
            description += '\nEpisode description/links courtesy of https://hamroawaz.blogspot.com.'
            pubdate = (base_dt + timedelta(hours=ep_num)).strftime('%a, %d %b %Y %H:%M:%S %z')
            image = audiobook['cover_image_link'] or cover_image
            md5_digest = hashlib.md5(audiobook['title'].encode('utf-8')).hexdigest()
            guid = f'{md5_digest}{ep_num:03d}'

            item = ET.SubElement(channel, 'item')
            ET.SubElement(item, 'title').text = title
            ET.SubElement(item, itunes('subtitle')).text = subtitle
            _cdata_sub(item, 'description', description, cdata_map)
            ET.SubElement(item, 'pubDate').text = pubdate
            ET.SubElement(item, 'link').text = audiobook['link']
            ET.SubElement(item, 'guid', isPermaLink='false').text = guid
            ET.SubElement(item, 'enclosure', url=episode['link'], type='audio/mpeg')
            ET.SubElement(item, itunes('image'), href=image)
            ET.SubElement(item, itunes('explicit')).text = 'no'

            total_episode_count += 1
        audiobook_count += 1

    ET.indent(rss, space='    ')
    xml_str = ET.tostring(rss, encoding='unicode')

    for token, content in cdata_map.items():
        xml_str = xml_str.replace(token, f'<![CDATA[{content}]]>')

    with open(save_path, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(xml_str)
        f.write('\n')

    print(f'Saved RSS feed with {audiobook_count} audiobooks '
          f'with a total of {total_episode_count} episodes at {save_path}.')
