#include <iostream>
#include <thread>
#include <chrono>
#include <functional>
#include <cpp-httplib/httplib.hpp>
using namespace std;

class Download
{
public:
    void download(const string &host,const string &path, const function<void(const string &,const string &)> &callback)
    {
        cout<<"线程："<<this_thread.get_id()<<endl;
        httplib::Client client(host);
        auto resp=client.Get(Path)
        if (resp && resp->status==200)
        {
            callback(path,resp->body);
        }
    };
    void start_download(const string &host,const string &path, const function<void(const string &,const string &)> &callback)
    {
        thread thread()
    }
}

int main()
{
    auto d=Download();
    auto word_count=[](const string &path,const string &result) ->void{
        cout<<"下载完成"<<path<<": "<<result.length()<<endl;
    };
    d.start_download('http://localhost:8000','/novel1.txt',word_count);
    d.start_download('http://localhost:8000','/novel2.txt',word_count);
    d.start_download('http://localhost:8000','/novel3.txt',word_count);

    this_thread::sleep_for(chrono::milliseconds(1000*10));

    return 0;
}