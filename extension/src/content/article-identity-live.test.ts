// @vitest-environment jsdom
import {it,expect,vi,afterEach} from 'vitest';
import {existsSync,readFileSync} from 'node:fs';
import {dirname,join} from 'node:path';
import {JSDOM} from 'jsdom';
import {extractTweet} from './extract';
import {extractArticle} from './articles';
import {extractXDetailRecord} from './x';
afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();window.history.replaceState(null,'','/');});
it('binds the live quoted article root to its status identity',()=>{
 const repoFile=(p:string)=>{for(let dir=process.cwd();;){const c=join(dir,p);if(existsSync(c))return c;if(dirname(dir)===dir)throw new Error(`fixture not found: ${p}`);dir=dirname(dir);}};
 const source=JSON.parse(readFileSync(repoFile('docs/X-QUOTE-ARTICLE-DOM-OCT14.json'),'utf8'));
 const doc=new JSDOM(source.cards[0]).window.document;
 expect(extractTweet(doc.querySelector('article[data-testid="tweet"]')!)?.tweet_id).toBe('2101014272021008735');
 expect(extractArticle(doc,'https://x.com/i/article/2101014272021008735')).toMatchObject({content_state:'complete',title:'How To Master GTM Engineering (FULL COURSE)'});
});
it('settles the authored article end without waiting for unrelated replies below it',async()=>{
 vi.useFakeTimers();
 window.history.replaceState(null,'','/coldemailchris/status/2101014272021008735');
 document.body.innerHTML='<a data-testid="AppTabBar_Profile_Link" href="/OverTimeBharat"></a><article data-testid="tweet"><div data-testid="User-Name">Christian @coldemailchris</div><a href="/coldemailchris/status/2101014272021008735"></a><article data-testid="twitterArticleReadView"><h1>Authored article</h1><div data-testid="longformRichTextComponent"><p>Complete authored article text with its final paragraph, while unrelated replies continue loading below.</p></div></article></article>';
 vi.spyOn(document.documentElement,'scrollHeight','get').mockReturnValue(40000);
 vi.spyOn(document.body,'scrollHeight','get').mockReturnValue(40000);
 const body=document.querySelector('[data-testid="longformRichTextComponent"]')!;
 vi.spyOn(window,'scrollBy').mockImplementation(()=>{});
 vi.spyOn(body,'getBoundingClientRect').mockReturnValue({bottom:600,top:100,height:500,width:600,left:0,right:600,x:0,y:100,toJSON(){}});
 const pending=extractXDetailRecord(document,{tweetId:'2101014272021008735',expectThread:false,expectArticle:true});
 await vi.advanceTimersByTimeAsync(32000);
 expect(await pending).toMatchObject({record:{tweet_id:'2101014272021008735',content_state:'complete',article:{full_body_source_end_observed:true}}});
});
