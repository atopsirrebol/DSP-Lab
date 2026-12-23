// Crossfade two synchronized outputs, both delayed by 128 samples.
#include <algorithm>
#include <fstream>
#include <sstream>
#include <string>
using namespace std;
int main(int argc,char**argv){
    if(argc!=2)return 1;
    string p=argv[1];
    ifstream tr(p+"/state.csv"),in(p+"/pair.bin",ios::binary),
        q(p+"/q6.bin",ios::binary),n(p+"/hybrid.bin",ios::binary);
    ofstream out(p+"/switch.bin",ios::binary),log(p+"/mix.txt");
    string row;getline(tr,row);
    int excitation=0;
    double alpha=0;
    while(getline(tr,row)){
        double pair[256],a[128],b[128];
        if(!in.read((char*)pair,sizeof pair)||!q.read((char*)a,sizeof a)||!n.read((char*)b,sizeof b))return 2;
        replace(row.begin(),row.end(),',',' ');
        istringstream r(row);
        double t,ratio,msc,pn,pc,near,change;
        if(!(r>>t>>ratio>>msc>>pn>>pc>>near>>change))return 3;
        double x=0;
        for(int j=0;j<128;j++)x+=pair[2*j]*pair[2*j];
        excitation=x>.0128?min(32,excitation+1):max(0,excitation-4);
        bool allow=t>1 && excitation>=24 && change>.5 && ratio>.10;
        double next=allow?min(.9,alpha+.45):max(0.,alpha-.3);
        for(int j=0;j<128;j++)a[j]+=(b[j]-a[j])*(alpha+(next-alpha)*(j+1)/128);
        alpha=next;log<<alpha<<'\n';
        out.write((char*)a,sizeof a);
    }
    return tr.eof()&&out&&log?0:4;
}
