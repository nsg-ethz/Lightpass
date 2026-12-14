package ch.ethz.systems.netbench.core;
import ch.ethz.systems.netbench.core.network.Event;

class Runner implements Runnable {
   private Thread t;
   private String threadName;
   private Event event;
   
   Runner(String name, Event event) {
      this.threadName = name;
      this.event = event;
   }
   
   public void run() {
      event.trigger();
      //System.out.println(event);
      
   }
   
   public void start () {
      if (t == null) {
         t = new Thread (this, threadName);
         t.start();
      }
   }
}