export type Card={id:string,rule:string,values:Record<string,number>}
export type Row={inputs:string[],output:number,id:string,name:string,shared?:boolean,math?:string}
export type State={hostOnly:boolean,dashboard:{name:string,phase:string}[],code:string,me:string,host:string,status:string,mode:string,rounds:number,players:{id:string,name:string,team:string,ready:boolean,connected:boolean}[],round_id:string|null,number:number,server_now:number,ends_at:number,difficulty:string,team:string,cards:Card[],clues:Row[],marks:string[],votes:Record<string,string>,needed:number,credits:number,log:Row[],locked:boolean,answer:string,choice:string,points:number,taken:number,best:string[],ranking:{rank:number,name:string,score:number,correct:number,used:number}[]}
export type Send=(type:string,payload?:object)=>void
export type Props={s:State,send:Send}
