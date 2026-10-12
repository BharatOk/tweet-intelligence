"""Library status criteria must filter before ranking and pagination."""
import unittest
from unittest.mock import Mock
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from backend.tweet_intelligence import core, repository, search, transcripts
from backend.tweet_intelligence.db_owner import DatabaseOwner

class StatusFilter(unittest.TestCase):
    def setUp(self):
        self.db=DatabaseOwner(':memory:');self.db.init_schema()
        self.engine=Mock(degraded=True);self.engine.embed_query.return_value=None
        self.now=datetime.now(timezone.utc)
    def tearDown(self):self.db.close()
    def tweet(self, identity, state):
        self.db.execute('INSERT INTO tweets(tweet_id,url,raw_text,clean_text,collected_at,posted_at,content_state) VALUES (?,?,?,?,?,?,?)',
            [identity,'https://x.com/i/status/'+identity,'shared search term','shared search term',self.now,self.now,state])
    def test_filter_precedes_keyword_cap_and_pagination(self):
        for i in range(105):self.tweet(str(i),'complete')
        self.tweet('only_partial','partial')
        result=search.search_content(self.db,'shared',engine=self.engine,capture_status='partial')
        self.assertEqual([item['id'] for item in result['items']],['only_partial'])
        result=search.search_content(self.db,'',engine=self.engine,allow_empty=True,capture_status='complete',offset=100,limit=5)
        self.assertEqual(result['total'],105);self.assertEqual(len(result['items']),5)
        self.assertTrue(all(item['capture_status']=='complete' for item in result['items']))
    def test_status_uses_retained_track_not_new_fetch_state(self):
        repository.upsert_channel(self.db,{'channel_id':'UC_test','name':'Test','rss_url':'https://www.youtube.com/feeds/videos.xml?channel_id=UC_test'})
        repository.upsert_video(self.db,{'video_id':'video','channel_id':'UC_test','title':'Video','url':'https://www.youtube.com/watch?v=video','transcript_status':'pending'})
        repository.upsert_transcript(self.db,transcripts.build_transcript_payload('video','en',False,[{'text':'Saved source','start':0,'duration':1}]))
        result=search.search_content(self.db,'',kind='video',allow_empty=True,engine=self.engine,capture_status='complete')
        self.assertEqual(result['total'],1)
        self.assertEqual(search.search_content(self.db,'',kind='video',allow_empty=True,engine=self.engine,capture_status='partial')['total'],0)
    def test_get_and_post_enforce_the_same_filter_and_validation(self):
        self.tweet('saved','complete');self.tweet('incomplete','partial')
        app=core.create_app(db_owner=self.db);app.state.embedding_engine=self.engine
        client=TestClient(app)
        for method in ['get','post']:
            for state,total,status in [('partial',1,200),('complete',1,200),('nonsense',None,400),('',None,400)]:
                with self.subTest(method=method,state=state):
                    args={'params':{'capture_status':state}} if method=='get' else {'json':{'capture_status':state}}
                    response=getattr(client,method)('/v1/search',**args)
                    self.assertEqual(response.status_code,status)
                    if status==200:self.assertEqual(response.json()['data']['total'],total)
