#!/usr/bin/env python3
"""
Test script for EmailCrawler API
Demonstrates streaming functionality
"""

import asyncio
import json
import aiohttp
import time
from datetime import datetime


async def test_api():
    """Test the EmailCrawler API with streaming"""
    
    api_base = "http://localhost:8035"
    
    # Test settings
    crawl_settings = {
        "url": "https://example.com",
        "max_concurrent_requests": 5,
        "rate_limit_per_second": 2.0,
        "max_pages_per_domain": 10,
        "max_depth": 1,
        "timeout": 15,
        "user_agent": "EmailCrawler-Test/1.0"
    }
    
    print("🚀 Testing EmailCrawler API")
    print("=" * 50)
    
    async with aiohttp.ClientSession() as session:
        
        # 1. Test API info
        print("1. Getting API info...")
        async with session.get(f"{api_base}/") as response:
            if response.status == 200:
                data = await response.json()
                print(f"   ✅ API: {data['name']} v{data['version']}")
            else:
                print(f"   ❌ Failed to get API info: {response.status}")
                return
        
        # 2. Start crawling job
        print("\n2. Starting crawling job...")
        async with session.post(
            f"{api_base}/crawl",
            json=crawl_settings,
            headers={"Content-Type": "application/json"}
        ) as response:
            
            if response.status == 200:
                result = await response.json()
                job_id = result["job_id"]
                print(f"   ✅ Job started: {job_id}")
                print(f"   📡 Stream URL: {result['stream_url']}")
            else:
                error_data = await response.json()
                print(f"   ❌ Failed to start job: {error_data}")
                return
        
        # 3. Stream progress
        print("\n3. Streaming progress...")
        print("-" * 30)
        
        try:
            # Use EventSource-like streaming
            async with session.get(f"{api_base}/crawl/{job_id}/stream") as response:
                if response.status == 200:
                    last_progress = 0
                    
                    async for line in response.content:
                        line = line.decode('utf-8').strip()
                        
                        if line.startswith('data: '):
                            data_json = line[6:]  # Remove 'data: ' prefix
                            
                            try:
                                data = json.loads(data_json)
                                
                                # Skip end signal
                                if data.get('type') == 'end':
                                    print("   📡 Stream ended")
                                    break
                                
                                # Show progress updates
                                if 'progress_percentage' in data:
                                    progress = data['progress_percentage']
                                    status = data['status']
                                    message = data['message']
                                    
                                    # Only show significant progress changes
                                    if progress != last_progress or status == 'completed':
                                        timestamp = datetime.now().strftime("%H:%M:%S")
                                        print(f"   [{timestamp}] {status.upper()}: {message}")
                                        
                                        if 'urls_discovered' in data:
                                            print(f"   📊 URLs: {data['urls_discovered']} discovered, "
                                                  f"{data['urls_crawled']} crawled, "
                                                  f"{data['emails_found']} emails found")
                                        
                                        if data.get('current_url'):
                                            print(f"   🔗 Current: {data['current_url']}")
                                        
                                        last_progress = progress
                                        
                                        # Show final results
                                        if status == 'completed' and 'emails' in data:
                                            print("\n   🎉 CRAWLING COMPLETED!")
                                            print(f"   📧 Found {len(data['emails'])} emails:")
                                            for email in data['emails'][:10]:  # Show first 10
                                                print(f"      • {email}")
                                            if len(data['emails']) > 10:
                                                print(f"      ... and {len(data['emails']) - 10} more")
                                            
                                            return data  # Return final result
                                        
                                        elif status == 'failed':
                                            print(f"   ❌ CRAWLING FAILED: {data.get('error', 'Unknown error')}")
                                            return None
                                
                            except json.JSONDecodeError:
                                if data_json.strip():  # Ignore empty lines
                                    print(f"   ⚠️  Invalid JSON: {data_json}")
                                    
                else:
                    print(f"   ❌ Failed to connect to stream: {response.status}")
                    return None
                    
        except Exception as e:
            print(f"   ❌ Streaming error: {e}")
            
            # 4. Fallback: Get final result directly
            print("\n4. Getting final result...")
            await asyncio.sleep(2)  # Wait a bit
            
            async with session.get(f"{api_base}/crawl/{job_id}") as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"   ✅ Final status: {result['status']}")
                    if result['status'] == 'completed':
                        print(f"   📧 Emails found: {result['total_emails_found']}")
                        print(f"   📄 URLs crawled: {result['total_urls_crawled']}")
                    return result
                else:
                    print(f"   ❌ Failed to get result: {response.status}")
                    return None
        
        # 5. List all jobs
        print("\n5. Listing all jobs...")
        async with session.get(f"{api_base}/jobs") as response:
            if response.status == 200:
                jobs_data = await response.json()
                print(f"   📋 Total jobs: {len(jobs_data['jobs'])}")
                for job in jobs_data['jobs'][-3:]:  # Show last 3 jobs
                    print(f"   • {job['job_id'][:8]}... - {job['status']} - {job['url']}")
            else:
                print(f"   ❌ Failed to list jobs: {response.status}")


async def main():
    """Main test function"""
    print("EmailCrawler API Test")
    print("Make sure the API server is running: python run_api.py")
    print()
    
    # Quick connectivity test
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("http://localhost:8035/", timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    print("✅ API server is running!")
                else:
                    print(f"❌ API server returned status {response.status}")
                    return
    except Exception as e:
        print(f"❌ Cannot connect to API server: {e}")
        print("Please start the server with: python run_api.py")
        return
    
    # Run the test
    start_time = time.time()
    result = await test_api()
    end_time = time.time()
    
    print("\n" + "=" * 50)
    print(f"⏱️  Test completed in {end_time - start_time:.2f} seconds")
    
    if result:
        print("✅ API test successful!")
    else:
        print("❌ API test failed!")


if __name__ == "__main__":
    asyncio.run(main()) 